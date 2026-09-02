"""Tests for grounded generation (AC-02, AC-05, AC-06) and its abstention paths (NFR-05)."""

from __future__ import annotations

import json
import os
from unittest.mock import MagicMock

import pytest

from brokerage_assistant.config.loader import AppConfig, load_config
from brokerage_assistant.generation.generate import _parse_llm_response, generate_answer
from brokerage_assistant.generation.prompt import build_prompt
from brokerage_assistant.ingestion.chunking import Chunk
from brokerage_assistant.retrieval.pipeline import RetrievalPipeline

_SAMPLE_CHUNK = Chunk(
    chunk_id="MFO-01:MFO-01.1",
    doc_id="MFO-01",
    doc_type="margin_fo_policy",
    doc_title="Initial Margin Requirements for Index Futures",
    clause_id="MFO-01.1",
    clause_title="Base Initial Margin",
    text="Northbridge Securities requires an initial margin of 12% of contract value.",
    source_path="corpus/margin_fo_policy/MFO-01_initial-margin-index-futures.md",
)


def _mock_pipeline(scored: list[tuple[Chunk, float]]) -> MagicMock:
    pipeline = MagicMock(spec=RetrievalPipeline)
    pipeline.retrieve_with_scores.return_value = scored
    return pipeline


# --- Prompt construction (no API call) -------------------------------------


def test_prompt_includes_guardrail_rules_and_context() -> None:
    prompt = build_prompt("What is the margin for index futures?", [_SAMPLE_CHUNK])

    assert "Citation-required" in prompt
    assert "Abstention-preferred" in prompt
    assert "no advice" in prompt.lower()
    assert "out of scope" in prompt.lower()
    assert "MFO-01" in prompt
    assert "What is the margin for index futures?" in prompt


# --- Abstention triggers that never touch Gemini ---------------------------


def test_abstains_when_retrieval_returns_nothing() -> None:
    config = load_config()
    answer = generate_answer("irrelevant question", _mock_pipeline([]), config)

    assert answer.abstained is True
    assert answer.confidence == "none"
    assert answer.citations == []


def test_abstains_when_top_score_below_threshold() -> None:
    config = load_config()
    below_threshold = config.retrieval.min_rerank_score - 1.0
    pipeline = _mock_pipeline([(_SAMPLE_CHUNK, below_threshold)])

    answer = generate_answer("irrelevant question", pipeline, config)

    assert answer.abstained is True


# --- NFR-05: fallback to abstention when the Gemini call fails -------------


def test_abstains_when_gemini_call_fails_after_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    import brokerage_assistant.generation.generate as generate_module

    def _always_fails(*args: object, **kwargs: object) -> str:
        raise RuntimeError("simulated Gemini outage")

    monkeypatch.setattr(generate_module, "generate_text", _always_fails)

    config = load_config()
    above_threshold = config.retrieval.min_rerank_score + 1.0
    pipeline = _mock_pipeline([(_SAMPLE_CHUNK, above_threshold)])

    answer = generate_answer("What is the margin for index futures?", pipeline, config)

    assert answer.abstained is True
    assert answer.confidence == "none"


# --- Response parsing: well-formed answer, and the hallucination guard -----


def test_parse_llm_response_builds_valid_answer_from_real_citation() -> None:
    raw = json.dumps(
        {
            "abstained": False,
            "answer": "The initial margin is 12% of contract value.",
            "citations": [{"doc_id": "MFO-01", "clause_id": "MFO-01.1"}],
            "applicable_clause": "MFO-01.1",
            "threshold_or_timeline": "12% of contract value",
            "required_action": None,
            "confidence": "high",
        }
    )

    answer = _parse_llm_response(raw, [_SAMPLE_CHUNK])

    assert answer.abstained is False
    assert len(answer.citations) == 1
    assert answer.citations[0].doc_id == "MFO-01"
    assert answer.confidence == "high"


def test_parse_llm_response_forces_abstention_on_hallucinated_citation() -> None:
    raw = json.dumps(
        {
            "abstained": False,
            "answer": "Some answer.",
            "citations": [{"doc_id": "NOT-A-REAL-DOC", "clause_id": "NOT-A-REAL-CLAUSE"}],
            "confidence": "high",
        }
    )

    answer = _parse_llm_response(raw, [_SAMPLE_CHUNK])

    assert answer.abstained is True
    assert answer.citations == []


# --- Real LLM path: end-to-end grounded answer ------------------------------


@pytest.mark.skipif(
    not os.environ.get("GOOGLE_API_KEY"),
    reason="requires a real GOOGLE_API_KEY to call Gemini",
)
def test_generate_answer_end_to_end_with_real_gemini() -> None:
    """AC-02/AC-06: a real in-corpus question should return a non-abstained,
    cited, schema-valid answer from a live Gemini call."""
    pipeline = RetrievalPipeline.build()
    answer = generate_answer(
        "What is the initial margin requirement for index futures?", pipeline
    )
    print(f"\n{answer.model_dump_json(indent=2)}")

    assert answer.abstained is False
    assert len(answer.citations) >= 1
    assert answer.confidence in {"high", "medium", "low"}
