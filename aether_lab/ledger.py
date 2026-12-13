"""Long-term experiment memory on the ``lab-ledger`` branch: schema, validation and idempotent append.

Only the trusted ``lab-ledger.yml`` workflow writes the branch, from code on ``main``, reading artifact files as
data. A candidate never receives a GitHub credential or the ledger. Layout on the branch:

- ``entries/<run_id>.json``    one validated entry per experiment (append-only; an existing file is never changed)
- ``candidates/<sha256>.py``   source of every correct candidate, accepted or not (stored, never executed here; 4.85 archive)
- ``summary.json``             rebuilt from entries: counts, best result, recent outcomes, failure reasons, the archive
                               of elites per niche (``archive.py``) and the proposer strategies' results (``strategy.py``)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from . import archive, strategy

ENTRY_SCHEMA = "aether-lab-ledger-entry@1"
SUMMARY_SCHEMA = "aether-lab-ledger-summary@1"
MAX_ENTRY_BYTES = 20_000
MAX_CANDIDATE_BYTES = 8_000
STATUSES = {"accepted", "rejected", "failed"}
CLASSES = {"none", "temporary", "critical", "experimental", "system"}
_SHA = re.compile(r"^[0-9a-f]{64}$")
_RUN_ID = re.compile(r"^[0-9]{1,20}$")
_SECRET = re.compile(r"AIza[0-9A-Za-z_\-]{20,}|gh[pousr]_[0-9A-Za-z]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY")
RECENT = 20
TARGET_ID = re.compile(r"^[a-z][a-z0-9_]{0,40}$")


def _read(path: Path) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _target_id(task_decision: dict, report: dict | None) -> str:
    value = str(task_decision.get("target") or (report or {}).get("target") or "unique_sorted")
    return value if TARGET_ID.match(value) else "unique_sorted"


def build_entry(artifact_dir: Path, run_id: str) -> tuple[dict, str | None]:
    """Build an entry (and the accepted candidate source, if any) from one run's artifact files."""
    report = _read(artifact_dir / "evolution-report.json")
    decision = _read(artifact_dir / "decision.json") or {}
    usage = _read(artifact_dir / "api-usage.json") or {}
    error = _read(artifact_dir / "experiment-error.json")
    task_decision = _read(artifact_dir / "task-decision.json") or {}
    evaluation = (report or {}).get("benchmark_evaluation") or {}
    status = "failed" if report is None else str(report.get("status", "rejected"))
    entry = {
        "schema": ENTRY_SCHEMA, "run_id": str(run_id), "cycle": int(decision.get("cycle", 0) or 0),
        "recorded_at": datetime.now(timezone.utc).isoformat(), "target": _target_id(task_decision, report),
        "hypothesis": str((task_decision.get("hypothesis") or {}).get("statement", ""))[:200],
        "task_kind": str(task_decision.get("decision", "unknown"))[:40],
        "status": status, "correctness": (report or {}).get("correctness", "none"),
        "baseline_sha256": (report or {}).get("baseline_sha256"),
        "candidate_sha256": (report or {}).get("candidate_sha256"),
        "speedup_median": evaluation.get("median_of_median_ratios"),
        "speedup_min": evaluation.get("min_median_ratio"),
        "noise": evaluation.get("max_noise"), "spread": evaluation.get("worst_spread"),
        "benchmark_verdict": evaluation.get("verdict"), "benchmark_reasons": list(evaluation.get("reasons", []))[:6],
        "failure_class": decision.get("class", "none") if status == "failed" or decision.get("class") else "none",
        "failure_reason": (decision.get("reason") or (error or {}).get("message", ""))[:300] if status == "failed" else "",
        "stop_reason": decision.get("stop_reason", ""),
        "api": {key: usage.get(key, 0) for key in ("requests", "retries", "estimated_tokens", "reported_total_tokens")},
        "api_status_counts": usage.get("status_counts", {}),
    }
    chosen = task_decision.get("strategy") if isinstance(task_decision.get("strategy"), dict) else {}
    if strategy.valid_genome(chosen.get("genome")) and chosen.get("id") == strategy.strategy_id(chosen["genome"]):
        entry["strategy"] = {"id": chosen["id"], "genome": chosen["genome"]}
    lineage = task_decision.get("archive") if isinstance(task_decision.get("archive"), dict) else {}
    parent = lineage.get("parent_sha256")
    entry["parent_sha256"] = parent if isinstance(parent, str) and _SHA.match(parent) else None
    source = None
    candidate = artifact_dir / "candidate.py"
    if entry["correctness"] == "pass" and status in ("accepted", "rejected") and candidate.is_file():
        source = candidate.read_text(encoding="utf-8")  # every correct candidate is a stepping stone for the archive
        entry["niche"] = archive.niche(source)
    return entry, source


def validate_entry(entry: object, source: str | None = None) -> list[str]:
    errors: list[str] = []
    if not isinstance(entry, dict):
        return ["entry is not an object"]
    if entry.get("schema") != ENTRY_SCHEMA:
        errors.append("wrong schema")
    if not _RUN_ID.match(str(entry.get("run_id", ""))):
        errors.append("run_id must be digits")
    if entry.get("status") not in STATUSES:
        errors.append("status must be accepted, rejected or failed")
    if not TARGET_ID.match(str(entry.get("target", "unique_sorted"))):
        errors.append("target must be a registry id")
    if entry.get("failure_class", "none") not in CLASSES:
        errors.append("unknown failure_class")
    for key in ("baseline_sha256", "candidate_sha256"):
        if entry.get(key) is not None and not _SHA.match(str(entry[key])):
            errors.append(f"{key} is not a sha256")
    for key in ("cycle",):
        if not isinstance(entry.get(key), int) or entry[key] < 0:
            errors.append(f"{key} must be a non-negative integer")
    for key in ("speedup_median", "speedup_min", "noise", "spread"):
        value = entry.get(key)
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value < 0):
            errors.append(f"{key} must be a non-negative number or null")
    if entry.get("status") == "accepted":
        if entry.get("correctness") != "pass" or entry.get("benchmark_verdict") != "accepted":
            errors.append("accepted entry needs correctness pass and an accepted benchmark")
        if source is None or hashlib.sha256(source.encode()).hexdigest() != entry.get("candidate_sha256"):
            errors.append("accepted entry needs its candidate source matching candidate_sha256")
    if source is not None and len(source.encode()) > MAX_CANDIDATE_BYTES:
        errors.append("candidate source too large")
    if source is not None and (entry.get("correctness") != "pass"
                               or hashlib.sha256(source.encode()).hexdigest() != entry.get("candidate_sha256")):
        errors.append("a stored source needs correctness pass and must match candidate_sha256")
    if entry.get("niche") is not None and not archive.NICHE.match(str(entry["niche"])):
        errors.append("niche is malformed")
    if entry.get("parent_sha256") is not None and not _SHA.match(str(entry["parent_sha256"])):
        errors.append("parent_sha256 is not a sha256")
    chosen = entry.get("strategy")
    if chosen is not None and (not isinstance(chosen, dict) or not strategy.valid_genome(chosen.get("genome"))
                               or chosen.get("id") != strategy.strategy_id(chosen["genome"])):
        errors.append("strategy is malformed")
    text = json.dumps(entry, sort_keys=True)
    if len(text.encode()) > MAX_ENTRY_BYTES:
        errors.append("entry too large")
    if _SECRET.search(text) or (source is not None and _SECRET.search(source)):
        errors.append("entry contains something that looks like a credential")
    return errors


def rebuild_summary(ledger_dir: Path) -> dict:
    entries = []
    for path in sorted((ledger_dir / "entries").glob("*.json")):
        value = _read(path)
        if value is not None and not validate_entry(value, None if value.get("status") != "accepted" else _candidate(ledger_dir, value)):
            entries.append(value)
    entries.sort(key=lambda item: (item.get("recorded_at", ""), item["run_id"]))
    accepted = [e for e in entries if e["status"] == "accepted" and e.get("speedup_min")]
    best = max(accepted, key=lambda e: e["speedup_min"], default=None)
    reasons: dict[str, int] = {}
    for entry in entries:
        key = entry.get("failure_reason") or (entry.get("benchmark_reasons") or [""])[0]
        if entry["status"] != "accepted" and key:
            key = re.sub(r"\d+(\.\d+)?", "#", key)[:120]
            reasons[key] = reasons.get(key, 0) + 1
    return {
        "schema": SUMMARY_SCHEMA, "entries": len(entries), "by_target": _by_target(entries),
        "by_status": {s: sum(1 for e in entries if e["status"] == s) for s in sorted(STATUSES)},
        "distinct_accepted_total": len({e["candidate_sha256"] for e in entries if e["status"] == "accepted" and e.get("candidate_sha256")}),
        "rate_limited_entries": sum(1 for e in entries if (e.get("api_status_counts") or {}).get("http_429")),
        "best": None if best is None else {k: best[k] for k in ("run_id", "candidate_sha256", "speedup_min", "speedup_median", "noise")},
        "api_requests_total": sum(int(e.get("api", {}).get("requests", 0)) for e in entries),
        "estimated_tokens_total": sum(int(e.get("api", {}).get("estimated_tokens", 0)) for e in entries),
        "failure_reasons": dict(sorted(reasons.items(), key=lambda kv: -kv[1])[:10]),
        "recent": [{k: e.get(k) for k in ("run_id", "status", "speedup_min", "failure_class")} for e in entries[-RECENT:]],
        "archive": archive.build([_with_niche(ledger_dir, e) for e in entries]),
        "strategies": strategy.stats(entries),
    }


def _with_niche(ledger_dir: Path, entry: dict) -> dict:
    """Entries written before 4.85 have no niche; an accepted one still has its source, so the niche is derived from it."""
    if entry.get("niche") or entry.get("correctness") != "pass":
        return entry
    source = _candidate(ledger_dir, entry)
    return dict(entry, niche=archive.niche(source)) if source else entry


def _by_target(entries: list[dict]) -> dict:
    """Per-target experience used to choose the next research target (entries are sorted oldest first)."""
    result: dict[str, dict] = {}
    for entry in entries:
        item = result.setdefault(entry.get("target", "unique_sorted"), {
            "entries": 0, "accepted": 0, "rejected": 0, "failed": 0, "best_speedup_min": None,
            "best_candidate_sha256": None, "last_status": None, "last_run_id": None, "since_last_accepted": 0, "recent": [],
            "distinct_accepted": 0, "_accepted_shas": set()})
        item["entries"] += 1
        item[entry["status"]] += 1
        speed = entry.get("speedup_min")
        if entry["status"] == "accepted" and speed and (item["best_speedup_min"] is None or speed > item["best_speedup_min"]):
            item["best_speedup_min"] = speed
            item["best_candidate_sha256"] = entry.get("candidate_sha256")
        if entry["status"] == "accepted" and entry.get("candidate_sha256"):
            item["_accepted_shas"].add(entry["candidate_sha256"])  # 4.97: repeats of one candidate are not new knowledge
            item["distinct_accepted"] = len(item["_accepted_shas"])
        item["since_last_accepted"] = 0 if entry["status"] == "accepted" else item["since_last_accepted"] + 1
        item["last_status"], item["last_run_id"] = entry["status"], entry["run_id"]
        item["recent"] = (item["recent"] + [{"status": entry["status"], "failure_class": entry.get("failure_class", "none")}])[-5:]
    for item in result.values():
        item.pop("_accepted_shas", None)
    return dict(sorted(result.items()))


def _candidate(ledger_dir: Path, entry: dict) -> str | None:
    path = ledger_dir / "candidates" / f"{entry.get('candidate_sha256')}.py"
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def append(ledger_dir: Path, entry: dict, source: str | None) -> str:
    """Validate and store one entry. Returns 'added', 'duplicate' or raises ValueError. Existing files are never changed."""
    errors = validate_entry(entry, source)
    if errors:
        raise ValueError("; ".join(errors))
    entries = ledger_dir / "entries"
    entries.mkdir(parents=True, exist_ok=True)
    target = entries / f"{entry['run_id']}.json"
    if target.exists():
        return "duplicate"
    if source is not None:
        (ledger_dir / "candidates").mkdir(parents=True, exist_ok=True)
        (ledger_dir / "candidates" / f"{entry['candidate_sha256']}.py").write_text(source, encoding="utf-8")
    target.write_text(json.dumps(entry, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (ledger_dir / "summary.json").write_text(json.dumps(rebuild_summary(ledger_dir), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return "added"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-dir", type=Path, required=True)
    parser.add_argument("--ledger-dir", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    entry, source = build_entry(args.artifact_dir, args.run_id)
    print(append(args.ledger_dir, entry, source), args.run_id)


if __name__ == "__main__":
    main()
