"""Tests for the structured output schema (AC-06) and its grounding invariants (AC-02)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from brokerage_assistant.schemas.answer import Citation, GroundedAnswer


def test_non_abstained_answer_requires_at_least_one_citation() -> None:
    with pytest.raises(ValidationError):
        GroundedAnswer(answer="Some answer.", citations=[], confidence="high", abstained=False)


def test_abstained_answer_must_report_confidence_none() -> None:
    with pytest.raises(ValidationError):
        GroundedAnswer(answer="Abstaining.", citations=[], confidence="low", abstained=True)


def test_valid_non_abstained_answer_constructs() -> None:
    answer = GroundedAnswer(
        answer="The initial margin is 12% of contract value.",
        citations=[Citation(doc_id="MFO-01", clause_id="MFO-01.1")],
        confidence="high",
        abstained=False,
    )
    assert answer.abstained is False


def test_valid_abstained_answer_constructs() -> None:
    answer = GroundedAnswer(
        answer="The corpus does not support an answer.",
        citations=[],
        confidence="none",
        abstained=True,
    )
    assert answer.abstained is True
