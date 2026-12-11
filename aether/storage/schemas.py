from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Signal(BaseModel):
    source: str
    content: str
    urgency: float = Field(ge=0, le=1)
    novelty: float = Field(ge=0, le=1)
    drive_alignment: float = Field(ge=0, le=1)
    salience: float = Field(default=0, ge=0, le=1)
    decay: float = Field(default=1, ge=0, le=1)


class ConsciousHypothesis(BaseModel):
    target_component: str
    intervention: str
    expected_effect: str
    metric_id: str | None = Field(default=None, pattern=r"^M-\d{2}$")
    risk_factors: list[str] = Field(default_factory=list)
    min_effect: float | None = Field(default=None, ge=0, le=1)
    stop_rule: str | None = Field(default=None, min_length=1, max_length=500)


class TruthValue(BaseModel):
    strength: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    evidence_count: int = Field(default=0, ge=0)


class Node(BaseModel):
    """Backward-compatible graph node envelope; v1 nodes remain valid."""

    id: str
    type: Literal[
        "module", "function", "prompt", "pattern", "bug", "metric", "concept",
        "test", "mcp_tool", "cli_command", "measurement",
    ] = "concept"
    name: str
    sti: float = Field(default=0, ge=0, le=1)
    path: str | None = Field(default=None, max_length=1024)
    content_hash: str | None = Field(
        default=None, pattern=r"^sha256:[0-9a-f]{64}$"
    )
    origin: Literal["structural", "measured", "hypothesis"] = "hypothesis"
    status: Literal["active", "stale", "contradicted"] = "active"
    evidence_ids: list[str] = Field(default_factory=list, max_length=1024)
    first_seen: datetime | None = None
    last_verified: datetime | None = None
    updated_at: datetime | None = None


class Hyperedge(BaseModel):
    """Graph-v2 edge contract with conservative defaults for legacy data."""

    id: str | None = Field(default=None, min_length=1, max_length=128)
    sources: list[str] = Field(min_length=1, max_length=1024)
    relation: Literal[
        "depends_on", "calls", "imports", "implements", "breaks_when",
        "optimized_by", "related_to", "tested_by", "exercised_by", "exposes", "measured_as",
        "bottlenecks", "regressed_by", "focuses_on", "prefers",
    ]
    targets: list[str] = Field(min_length=1, max_length=1024)
    strength: float = Field(default=0, ge=0, le=1)
    confidence: float = Field(default=0, ge=0, le=1)
    evidence_count: int = Field(default=0, ge=0)
    evidence_ids: list[str] = Field(default_factory=list, max_length=1024)
    origin: Literal["structural", "measured", "hypothesis"] = "hypothesis"
    status: Literal["active", "stale", "contradicted"] = "active"
    stale_since: datetime | None = None
    updated_at: datetime | None = None


class ObservationHost(BaseModel):
    model_config = ConfigDict(extra="forbid")

    os: str = Field(min_length=1, max_length=64)
    arch: str = Field(min_length=1, max_length=64)
    node: str = Field(min_length=1, max_length=64)
    host_class: str = Field(min_length=1, max_length=128)
    cpus: int | None = Field(default=None, ge=1, le=1024)


class Observation(BaseModel):
    """Validated, bounded envelope for one completed or rejected Reverse profile call."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1, max_length=128)
    run_id: str = Field(min_length=1, max_length=128)
    profile: str = Field(min_length=1, max_length=64)
    command: str = Field(min_length=1, max_length=128)
    args: list[str] = Field(default_factory=list, max_length=128)
    target: str | None = Field(default=None, max_length=1024)
    target_hash: str | None = Field(
        default=None, pattern=r"^sha256:[0-9a-f]{64}$"
    )
    repo_sha: str = Field(pattern=r"^[0-9a-f]{40}$")
    reverse_version: str = Field(min_length=1, max_length=32)
    host: ObservationHost
    started_at: datetime
    duration_ms: int = Field(ge=0, le=86_400_000)
    status: Literal[
        "completed", "failed", "timeout", "unavailable", "rejected", "unparsed"
    ]
    exit_code: int | None = Field(default=None, ge=-255, le=255)
    payload_digest: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    summary: dict[str, Any] = Field(default_factory=dict)
    coverage: dict[str, Any] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list, max_length=128)
    artifact_ref: str | None = Field(default=None, max_length=512)


class Evidence(BaseModel):
    """Provenance record; GROUND strength and TRACE origin are separate axes."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    id: str = Field(min_length=1, max_length=128)
    observation_id: str | None = Field(default=None, min_length=1, max_length=128)
    evidence_class: Literal["E0", "E1", "E2", "E3", "E4"] = Field(alias="class")
    trace_origin: Literal["ANCHORED", "DERIVED", "SIMULATED", "COUNTERFACTUAL"] | None = None
    parent_evidence_ids: list[str] = Field(default_factory=list, max_length=128)
    method: str = Field(min_length=1, max_length=128)
    input_hash: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    quality: float = Field(ge=0, le=1)
    session_id: str | None = Field(default=None, max_length=128)
    created_at: datetime

    @model_validator(mode="before")
    @classmethod
    def infer_trace_origin(cls, value):
        if not isinstance(value, dict) or value.get("trace_origin") is not None:
            return value
        payload = dict(value)
        evidence_class = payload.get("class", payload.get("evidence_class", "E0"))
        payload["trace_origin"] = (
            "SIMULATED" if evidence_class == "E0"
            else "DERIVED" if evidence_class == "E1"
            else "ANCHORED"
        )
        return payload


class Profile(BaseModel):
    """Static allowlist entry; callers cannot supply an arbitrary executable profile."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=64)
    command: str = Field(min_length=1, max_length=128)
    fixed_args: list[str] = Field(default_factory=list, max_length=128)
    mode: Literal["read-only", "controlled-exec"]
    target_scope: Literal["none", "repository", "corpus"]
    expected_schema: str = Field(min_length=1, max_length=128)
    timeout_seconds: int = Field(ge=1, le=120)
    max_output_bytes: int = Field(ge=1, le=1_048_576)
    schema_version: int = Field(default=1, ge=1)
    description: str = Field(min_length=1, max_length=512)
