"""Attention codelets and deterministic shadow ranking."""
from __future__ import annotations

import re
from aether.storage.schemas import Signal


def salience(signal):
    return 0.45 * signal.urgency + 0.30 * signal.novelty + 0.25 * signal.drive_alignment


def compete(candidates, capacity=3):
    for item in candidates:
        item.salience = salience(item) * item.decay
    winners = sorted(candidates, key=lambda item: (-item.salience, item.source))[:max(1, capacity)]
    winner_ids = {id(item) for item in winners}
    for item in candidates:
        if id(item) not in winner_ids:
            item.decay *= 0.8
    return winners


def _tokens(value):
    text = str(value)
    if len(text) > 4096:
        return set()
    return set(re.findall(r"[a-z0-9_./-]+", text.casefold()))


def novelty_score(content, recent_episodes, window=20):
    """Jaccard novelty over a bounded, validated episode window."""
    if isinstance(window, bool) or not isinstance(window, int) or not 1 <= window <= 100:
        raise ValueError("invalid_novelty_window")
    if not isinstance(content, str) or len(content) > 4096:
        return 0.0
    if recent_episodes is None:
        episodes = []
    elif isinstance(recent_episodes, (list, tuple)):
        episodes = recent_episodes[-window:]
    else:
        return 0.0
    current = _tokens(content)
    if not current:
        return 0.0
    similarities = []
    for episode in episodes:
        text = episode.get("content", "") if isinstance(episode, dict) else episode
        if not isinstance(text, str) or len(text) > 4096:
            continue
        prior = _tokens(text)
        union = current | prior
        similarities.append(len(current & prior) / len(union) if union else 0.0)
    return round(1.0 - max(similarities, default=0.0), 6)


def reverse_anomaly_summary(ledger=None):
    """Summarize a bounded measured ledger window; hypotheses never count as failures."""
    ledger = ledger if isinstance(ledger, dict) else {}
    raw_observations = ledger.get("observations", [])
    raw_contradictions = ledger.get("contradictions", [])
    observations = [
        item for item in raw_observations[-1000:]
        if isinstance(item, dict) and item.get("provenance", "measured") == "measured"
    ] if isinstance(raw_observations, (list, tuple)) else []
    failures = [item for item in observations if item.get("status") in {"failed", "timeout", "rejected"}]
    contradictions = [
        item for item in raw_contradictions[-1000:]
        if isinstance(item, dict) and item.get("status", "open") == "open"
        and item.get("origin") != "hypothesis"
    ] if isinstance(raw_contradictions, (list, tuple)) else []
    streak = 0
    for item in reversed(observations):
        if item.get("status") in {"failed", "timeout", "rejected"}:
            streak += 1
        else:
            break
    severity = min(
        1.0,
        0.25 * len(failures)
        + 0.2 * streak
        + 0.35 * len(contradictions),
    )
    return {
        "observation_count": len(observations),
        "failure_count": len(failures),
        "open_contradiction_count": len(contradictions),
        "failure_streak": streak,
        "sample_window": 1000,
        "severity": round(severity, 6),
        "anomaly": bool(failures or contradictions),
    }


def generate_shadow_codelets(stimulus="", owner_message=False, drives=None,
                             reverse_status=None, recent_episodes=None,
                             ledger=None, queue=None):
    """Generate richer G5 candidates without changing the legacy workspace."""
    drives = drives or {}
    status = reverse_status or {}
    anomaly = reverse_anomaly_summary(ledger)
    anomaly_active = anomaly["anomaly"] or status.get("status") == "failed"
    top_task = queue[0] if queue else {}
    curiosity_text = (
        "Inspect " + str(top_task.get("node_id", "queued knowledge gap"))
        + ": " + str(top_task.get("reason", "planner priority"))
        if queue else "Inspect unknown Reverse modules"
    )
    owner_novelty = novelty_score(stimulus or "No owner message", recent_episodes)
    homeostasis_text = "Review drive imbalance"
    homeostasis_novelty = novelty_score(homeostasis_text, recent_episodes)
    anomaly_text = str(anomaly)
    anomaly_novelty = novelty_score(anomaly_text, recent_episodes)
    curiosity_novelty = novelty_score(curiosity_text, recent_episodes)
    homeostasis_urgent = (
        float(drives.get("coherence", 0.5)) < 0.5
        or float(drives.get("efficiency", 0.5)) < 0.4
    )
    candidates = [
        Signal(source="OwnerCodelet", content=stimulus or "No owner message",
               urgency=1.0 if owner_message else 0.1, novelty=owner_novelty,
               drive_alignment=1.0 if owner_message else 0.2),
        Signal(source="HomeostasisCodelet", content="Review drive imbalance",
               urgency=0.8 if homeostasis_urgent else 0.35, novelty=homeostasis_novelty,
               drive_alignment=1.0 - float(drives.get("coherence", 0.5))),
        Signal(source="ReverseAnomalyCodelet", content=anomaly_text,
               urgency=0.15 + 0.85 * float(anomaly.get("severity", 0.0)) if anomaly_active else 0.1,
               novelty=anomaly_novelty,
               drive_alignment=1.0 - float(drives.get("efficiency", 0.5))),
        Signal(source="CuriosityCodelet", content=curiosity_text,
               urgency=0.55 if queue else 0.35, novelty=curiosity_novelty,
               drive_alignment=float(drives.get("curiosity", 0.5))),
    ]
    return compete(candidates, 3)


def shadow_codelet_report(legacy_candidates, shadow_candidates, capacity=3, determinism_verified=False):
    """Compare candidate rankings only; the caller must retain legacy winners."""
    legacy = sorted(legacy_candidates, key=lambda item: (-salience(item), item.source))[:capacity]
    shadow = sorted(shadow_candidates, key=lambda item: (-salience(item), item.source))[:capacity]
    legacy_ids = [item.source for item in legacy]
    shadow_ids = [item.source for item in shadow]
    legacy_repeat = [item.source for item in sorted(
        legacy_candidates, key=lambda item: (-salience(item), item.source)
    )[:capacity]]
    shadow_repeat = [item.source for item in sorted(
        shadow_candidates, key=lambda item: (-salience(item), item.source)
    )[:capacity]]
    return {
        "mode": "shadow",
        "determinism_verified": determinism_verified is True and legacy_ids == legacy_repeat and shadow_ids == shadow_repeat,
        "legacy_winners": legacy_ids,
        "shadow_winners": shadow_ids,
        "overlap": len(set(legacy_ids) & set(shadow_ids)),
        "capacity": capacity,
        "owner_wins_legacy": bool(legacy_ids and legacy_ids[0] == "OwnerCodelet"),
        "owner_wins_shadow": bool(shadow_ids and shadow_ids[0] == "OwnerCodelet"),
        "selection_changed": legacy_ids != shadow_ids,
        "selection_authority": "legacy",
    }



def select_codelet_winners(legacy_candidates, shadow_candidates, mode="shadow",
                           iteration_gate_passed=False, owner_message=False, capacity=3,
                           activation_authorized=False):
    """Keep legacy attention until iteration gates and explicit owner authorization pass."""
    report = shadow_codelet_report(legacy_candidates, shadow_candidates, capacity)
    owner_safe = not owner_message or (
        report["owner_wins_legacy"] and report["owner_wins_shadow"]
    )
    if (
        mode == "active" and iteration_gate_passed is True
        and activation_authorized is True and owner_safe
    ):
        return list(shadow_candidates)[:capacity], {
            **report,
            "mode": "active",
            "selection_authority": "shadow",
            "activation_gate": "passed",
        }
    return list(legacy_candidates)[:capacity], {
        **report,
        "mode": "shadow",
        "selection_authority": "legacy",
        "activation_gate": "blocked" if mode == "active" else "not_requested",
    }


def generate_codelets(stimulus="", owner_message=False, drives=None, reverse_status=None):
    drives, status = drives or {}, reverse_status or {}
    candidates = [
        Signal(source="OwnerCodelet", content=stimulus or "No owner message",
               urgency=1.0 if owner_message else .1, novelty=1.0 if owner_message else .2,
               drive_alignment=1.0 if owner_message else .2),
        Signal(source="HomeostasisCodelet", content="Review drive imbalance",
               urgency=.55, novelty=.5, drive_alignment=1-float(drives.get("coherence", .5))),
        Signal(source="ReverseAnomalyCodelet", content=str(status),
               urgency=.7 if status.get("status") == "failed" else .25,
               novelty=.7, drive_alignment=1-float(drives.get("efficiency", .5))),
        Signal(source="CuriosityCodelet", content="Inspect unknown Reverse modules",
               urgency=.35, novelty=.8, drive_alignment=float(drives.get("curiosity", .5)))
    ]
    return compete(candidates, 3)


def rank_motivation_candidates(candidates, capacity=3):
    """Return eligible shadow motivation candidates in deterministic score order."""
    if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 0:
        raise ValueError("capacity must be a non-negative integer")
    eligible = []
    for item in candidates:
        if not isinstance(item, dict) or item.get("status") != "eligible":
            continue
        score, identifier = item.get("score"), item.get("id")
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            continue
        if not 0.0 <= float(score) <= 1.0 or not isinstance(identifier, str):
            continue
        eligible.append(item)
    eligible.sort(key=lambda item: (-float(item["score"]), item["id"]))
    return eligible[:capacity]
