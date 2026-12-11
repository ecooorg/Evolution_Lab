"""Evidence-gated, shadow-only intrinsic motivation assessment."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


# Provisional G5-10 weights. These are shadow diagnostics, not action authority.
WEIGHTS = {
    "knowledge_gap": 0.14,
    "information_gain": 0.14,
    "prediction_error": 0.10,
    "novelty": 0.08,
    "goal_relevance": 0.18,
    "actionability": 0.16,
    "evidence_quality": 0.20,
}
PENALTIES = {"resource_cost": 0.10, "risk": 0.10}
DEFAULT_MAX_AGE_HOURS = 168


class MotivationSignal(BaseModel):
    """A normalized signal whose provenance can be traced to non-hypothesis evidence."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=160)
    source: str = Field(min_length=1, max_length=120)
    provenance: Literal["measured", "derived"]
    evidence_class: Literal["E1", "E2", "E3", "E4"]
    evidence_ids: list[str] = Field(min_length=1, max_length=64)
    observed_at: datetime
    status: Literal["active", "stale"] = "active"
    noisy: bool = False
    knowledge_gap: float = Field(ge=0, le=1)
    information_gain: float = Field(ge=0, le=1)
    prediction_error: float = Field(ge=0, le=1)
    novelty: float = Field(ge=0, le=1)
    goal_relevance: float = Field(ge=0, le=1)
    actionability: float = Field(ge=0, le=1)
    resource_cost: float = Field(ge=0, le=1)
    risk: float = Field(ge=0, le=1)
    evidence_quality: float = Field(ge=0, le=1)


def assess_motivation(payload, now=None, max_age_hours=DEFAULT_MAX_AGE_HOURS):
    """Validate and score one signal; invalid, stale, noisy or ungrounded inputs fail closed."""
    try:
        signal = MotivationSignal.model_validate(payload)
    except (ValidationError, TypeError, ValueError):
        return {"status": "rejected", "reason": "invalid_or_untrusted_signal", "score": None}

    timestamp = signal.observed_at
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    else:
        timestamp = timestamp.astimezone(timezone.utc)
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    else:
        current = current.astimezone(timezone.utc)
    if isinstance(max_age_hours, bool) or not isinstance(max_age_hours, (int, float)) or not math.isfinite(float(max_age_hours)) or max_age_hours <= 0:
        return {"status": "rejected", "reason": "invalid_freshness_policy", "score": None}
    age = current - timestamp
    if signal.status != "active":
        return {"status": "rejected", "reason": "stale_status", "score": None}
    if signal.noisy:
        return {"status": "rejected", "reason": "noisy_measurement", "score": None}
    if age < -timedelta(minutes=5):
        return {"status": "rejected", "reason": "future_observation", "score": None}
    if age > timedelta(hours=float(max_age_hours)):
        return {"status": "rejected", "reason": "expired_evidence", "score": None}
    if not signal.evidence_ids or len(set(signal.evidence_ids)) != len(signal.evidence_ids):
        return {"status": "rejected", "reason": "invalid_evidence_references", "score": None}

    values = signal.model_dump()
    positive = sum(WEIGHTS[key] * float(values[key]) for key in WEIGHTS)
    penalty = sum(PENALTIES[key] * float(values[key]) for key in PENALTIES)
    score = round(max(0.0, min(1.0, positive - penalty)), 6)
    return {
        "status": "eligible",
        "id": signal.id,
        "source": signal.source,
        "provenance": signal.provenance,
        "evidence_class": signal.evidence_class,
        "evidence_ids": list(signal.evidence_ids),
        "observed_at": timestamp.isoformat(),
        "age_hours": round(max(0.0, age.total_seconds() / 3600.0), 4),
        "score": score,
        "score_mode": "shadow_only",
        "weights_version": "motivation@1",
        "components": {key: float(values[key]) for key in (*WEIGHTS, *PENALTIES)},
    }
