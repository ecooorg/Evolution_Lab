from typing import Literal
from pydantic import BaseModel, Field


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
    risk_factors: list[str] = Field(default_factory=list)


class TruthValue(BaseModel):
    strength: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    evidence_count: int = Field(default=0, ge=0)


class Node(BaseModel):
    id: str
    type: Literal["module", "function", "prompt", "pattern", "bug", "metric", "concept"]
    name: str
    sti: float = Field(default=0, ge=0, le=1)
