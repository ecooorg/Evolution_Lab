"""Owner-authorized, evidence-gated G5 mode transitions stored outside protected config."""
from __future__ import annotations

import json
import re
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

_MODE_RE = re.compile(r"(?m)^  codelets:\s*(shadow|active|legacy)\s*$")
_OWNER_REF_RE = re.compile(
    r"^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/\d+#issuecomment-\d+$"
)


def _read_journal(journal_path):
    try:
        value = json.loads(Path(journal_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        value = {}
    return value if isinstance(value, dict) else {}


def _default_mode(settings_path):
    match = _MODE_RE.search(Path(settings_path).read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("g5_codelet_default_missing_or_invalid")
    return match.group(1)


def load_g5_activation_state(settings_path, journal_path):
    """Read effective mode and verifiable owner authorization; never edit protected settings."""
    journal = _read_journal(journal_path)
    mode = journal.get("mode", _default_mode(settings_path))
    if mode not in {"shadow", "active", "legacy"}:
        mode = "legacy"
    reference = journal.get("owner_authorization_ref")
    authorized = (
        isinstance(reference, str)
        and _OWNER_REF_RE.fullmatch(reference) is not None
        and journal.get("owner_authorization_verified") is True
    )
    return {
        "mode": mode,
        "authorized": authorized,
        "owner_authorization_ref": reference if authorized else None,
    }


def verify_owner_authorization_ref(reference, repository, owner_login, token=None):
    """Verify the referenced issue comment exists, belongs to the repository owner and is explicit."""
    match = _OWNER_REF_RE.fullmatch(reference or "")
    if match is None:
        return False
    comment_id = reference.rsplit("issuecomment-", 1)[-1]
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"),
           "GH_PROMPT_DISABLED": "1"}
    credential = token or os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if credential:
        env["GH_TOKEN"] = credential
    try:
        result = subprocess.run(
            ["gh", "api", f"repos/{repository}/issues/comments/{comment_id}"],
            capture_output=True, text=True, timeout=15, check=False, env=env,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    if result.returncode != 0:
        return False
    try:
        comment = json.loads(result.stdout or "{}")
    except (TypeError, ValueError):
        return False
    return (
        (comment.get("user") or {}).get("login") == owner_login
        and str(comment.get("body") or "").strip().casefold()
        == "i authorize aether g5 codelet activation"
    )


def apply_g5_activation(settings_path, journal_path, iteration_status, run_id, now=None,
                        owner_authorization_verified=False):
    """Update only the state journal after a passed iteration manifest and referenced owner approval."""
    settings_path = Path(settings_path)
    journal_path = Path(journal_path)
    state = load_g5_activation_state(settings_path, journal_path)
    current_mode = state["mode"]
    authorization_ref = state["owner_authorization_ref"]
    reference_valid = isinstance(authorization_ref, str) and _OWNER_REF_RE.fullmatch(authorization_ref) is not None
    authorized = reference_valid and (state["authorized"] or owner_authorization_verified is True)
    eligible = isinstance(iteration_status, dict) and iteration_status.get("status") == "passed"

    if current_mode == "active":
        action, target_mode = ("keep_active", "active") if authorized and eligible else ("rollback", "legacy")
    elif authorized and eligible:
        action, target_mode = "activate", "active"
    elif not authorized:
        action, target_mode = "unauthorized", current_mode
    else:
        action, target_mode = "wait", current_mode

    changed = target_mode != current_mode
    if changed:
        journal = _read_journal(journal_path)
        events = journal.get("events")
        if not isinstance(events, list):
            events = []
        timestamp = now or datetime.now(timezone.utc)
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        events.append({
            "action": action,
            "from": current_mode,
            "to": target_mode,
            "run_id": str(run_id),
            "created_at": timestamp.astimezone(timezone.utc).isoformat(),
            "owner_authorization_ref": authorization_ref,
            "owner_authorization_verified": authorized,
            "iteration_evidence": {
                "iterations_required": iteration_status.get("iterations_required", 0),
                "iterations_completed": iteration_status.get("iterations_completed", 0),
                "iterations_remaining": iteration_status.get("iterations_remaining", 0),
                "missing_scenarios": iteration_status.get("missing_scenarios", []),
                "run_ref": iteration_status.get("run_ref"),
                "runtime_comparison_count": iteration_status.get("comparison_count", 0),
                "max_shadow_overhead_ms": iteration_status.get("max_shadow_overhead_ms"),
                "owner_priority_violations": iteration_status.get("owner_priority_violations", 0),
                "determinism_failures": iteration_status.get("determinism_failures", 0),
            },
            "rollback_mode": "legacy",
            "runtime_owner_priority_guard": True,
        })
        journal.update({
            "mode": target_mode,
            "owner_authorization_ref": authorization_ref if action == "activate" else None,
            "owner_authorization_verified": action == "activate" and authorized,
            "events": events[-20:],
        })
        journal_path.parent.mkdir(parents=True, exist_ok=True)
        journal_path.write_text(
            json.dumps(journal, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return {
        "action": action,
        "from": current_mode,
        "to": target_mode,
        "changed": changed,
        "authorized": authorized,
        "eligible": eligible,
        "owner_authorization_ref": authorization_ref,
    }
