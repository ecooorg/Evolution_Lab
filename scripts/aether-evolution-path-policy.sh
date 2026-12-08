#!/usr/bin/env bash
# Shared evaluator for the settings.yaml evolution allowlist.
# Critic and the rollback workflow both consume security.allowed_evolution_paths.

_aether_read_allowed_paths() {
  local settings_file="$1"
  awk '
    /^  allowed_evolution_paths:[[:space:]]*$/ { in_list=1; next }
    in_list && /^  [[:alnum:]_]+:/ { in_list=0 }
    in_list && /^    - / { sub(/^    - /, ""); print }
  ' "$settings_file"
}

aether_evolution_max_changed_files() {
  local settings_file="$1"
  awk '/^  max_changed_files:[[:space:]]*/ { print $2; exit }' "$settings_file"
}

_aether_match_path_segments() {
  local path_index="$1"
  local pattern_index="$2"
  local token
  local next_index

  if (( pattern_index >= ${#_aether_path_pattern_parts[@]} )); then
    (( path_index == ${#_aether_path_parts[@]} ))
    return $?
  fi

  token="${_aether_path_pattern_parts[$pattern_index]}"
  if [[ "$token" == "**" ]]; then
    for ((next_index=path_index; next_index<=${#_aether_path_parts[@]}; next_index++)); do
      if _aether_match_path_segments "$next_index" "$((pattern_index + 1))"; then
        return 0
      fi
    done
    return 1
  fi

  (( path_index < ${#_aether_path_parts[@]} )) || return 1
  [[ "${_aether_path_parts[$path_index]}" == $token ]] || return 1
  _aether_match_path_segments "$((path_index + 1))" "$((pattern_index + 1))"
}

aether_evolution_path_allowed() {
  local candidate="$1"
  local settings_file="$2"
  local segment
  local pattern
  local -a _aether_path_parts=()
  local -a _aether_path_pattern_parts=()
  local -a allowed_patterns=()

  [[ -n "$candidate" && -f "$settings_file" ]] || return 1
  case "$candidate" in
    ./*) candidate="${candidate#./}" ;;
  esac
  case "$candidate" in
    /*|*\\*|*//*|*/) return 1 ;;
  esac

  IFS='/' read -r -a _aether_path_parts <<< "$candidate"
  for segment in "${_aether_path_parts[@]}"; do
    [[ -n "$segment" && "$segment" != "." && "$segment" != ".." ]] || return 1
  done

  mapfile -t allowed_patterns < <(_aether_read_allowed_paths "$settings_file")
  for pattern in "${allowed_patterns[@]}"; do
    [[ -n "$pattern" ]] || continue
    IFS='/' read -r -a _aether_path_pattern_parts <<< "$pattern"
    if _aether_match_path_segments 0 0; then
      return 0
    fi
  done
  return 1
}
