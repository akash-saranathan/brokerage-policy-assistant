"""Structured output schema for grounded answers (AC-06).

The model_validator below makes AC-02's "at least one citation per
non-abstained answer" a structural invariant, not just a prompting
convention - a GroundedAnswer that violates it cannot be constructed.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, model_validator


class Citation(BaseModel):
    doc_id: str
    clause_id: str
    doc_title: str = ""
    clause_title: str = ""


class GroundedAnswer(BaseModel):
    answer: str
    citations: list[Citation]
    applicable_clause: str | None = None
    threshold_or_timeline: str | None = None
    required_action: str | None = None
    confidence: Literal["high", "medium", "low", "none"]
    abstained: bool

    @model_validator(mode="after")
    def _enforce_grounding_invariants(self) -> GroundedAnswer:
        if not self.abstained and not self.citations:
            raise ValueError("A non-abstained answer must carry at least one citation (AC-02).")
        if self.abstained and self.confidence != "none":
            raise ValueError("An abstained answer must report confidence 'none'.")
        return self
