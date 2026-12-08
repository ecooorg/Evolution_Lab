#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/aether-evolution-path-policy.sh"
DEFAULT_SETTINGS_FILE="$PWD/aether/config/settings.yaml"
if [[ ! -f "$DEFAULT_SETTINGS_FILE" ]]; then
  DEFAULT_SETTINGS_FILE="$SCRIPT_DIR/../aether/config/settings.yaml"
fi
SETTINGS_FILE="${AETHER_POLICY_SETTINGS:-$DEFAULT_SETTINGS_FILE}"

: "${EVOLUTION_SHA:?EVOLUTION_SHA is required}"
if [[ ! "$EVOLUTION_SHA" =~ ^[0-9a-f]{40}$ ]]; then
  echo "Invalid evolution commit SHA" >&2
  exit 2
fi

for attempt in 1 2 3; do
  git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main
  git checkout -B main origin/main

  existing_revert="$(git log --fixed-strings --grep="This reverts commit $EVOLUTION_SHA." --format=%H origin/main)"
  if [ -n "$existing_revert" ]; then
    echo "Evolution commit is already reverted."
    exit 0
  fi

  git cat-file -e "$EVOLUTION_SHA^{commit}"
  subject="$(git show -s --format=%s "$EVOLUTION_SHA")"
  case "$subject" in
    "evo(reverse):"*) ;;
    *) echo "Refusing rollback: commit is not an Aether evolution commit." >&2; exit 3 ;;
  esac

  parent_line="$(git rev-list --parents -n 1 "$EVOLUTION_SHA")"
  if [ "$(wc -w <<< "$parent_line")" -ne 2 ]; then
    echo "Refusing rollback: evolution commit must have exactly one parent." >&2
    exit 4
  fi

  changed="$(git diff-tree --no-commit-id --name-only -r "$EVOLUTION_SHA")"
  count="$(printf '%s\n' "$changed" | sed '/^$/d' | wc -l)"
  max_changed_files="$(aether_evolution_max_changed_files "$SETTINGS_FILE")"
  if ! [[ "$max_changed_files" =~ ^[1-9][0-9]*$ ]]; then
    echo "Refusing rollback: invalid max_changed_files policy." >&2
    exit 5
  fi
  if [ "$count" -lt 1 ] || [ "$count" -gt "$max_changed_files" ]; then
    echo "Refusing rollback: expected 1..$max_changed_files changed files, found $count." >&2
    exit 5
  fi
  while IFS= read -r changed_path; do
    [ -n "$changed_path" ] || continue
    if ! aether_evolution_path_allowed "$changed_path" "$SETTINGS_FILE"; then
      echo "Refusing rollback outside evolution allowlist: $changed_path" >&2
      exit 6
    fi
  done <<< "$changed"

  git merge-base --is-ancestor "$EVOLUTION_SHA" origin/main
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  if ! git revert --no-edit "$EVOLUTION_SHA"; then
    git revert --abort || true
    echo "Rollback conflict; refusing to rewrite or force-push main." >&2
    exit 7
  fi

  if git push origin HEAD:refs/heads/main; then
    rollback_sha="$(git rev-parse HEAD)"
    if ! git show -s --format=%B "$rollback_sha" | grep -Fq "This reverts commit $EVOLUTION_SHA."; then
      echo "Local revert commit does not contain the expected rollback marker." >&2
      exit 8
    fi
    git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main
    if git merge-base --is-ancestor "$rollback_sha" origin/main; then
      echo "Remote rollback verified on origin/main."
      exit 0
    fi
    echo "Push returned success but the exact revert commit is not an ancestor of origin/main." >&2
    exit 8
  fi

  echo "main moved during rollback attempt $attempt; retrying against latest origin/main." >&2
  git revert --abort || true
  sleep "$attempt"
done

echo "Rollback push failed after three attempts; manual intervention is required." >&2
exit 9
