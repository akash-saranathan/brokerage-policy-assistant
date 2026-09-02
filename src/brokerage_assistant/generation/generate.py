"""Grounded generation: retrieve -> gate on confidence -> prompt -> call Gemini ->
validate structured output (AC-02, AC-05, AC-06).

Three independent abstention triggers, all producing the same GroundedAnswer
shape so callers never need to special-case "why" it abstained:
1. Retrieval returned nothing at all.
2. The top reranked result's score is below config.retrieval.min_rerank_score
   (retrieval itself has low confidence - abstain without even calling Gemini).
3. The Gemini call fails after retries (NFR-05), or its response can't be
   parsed, or every citation it returned turns out to reference a chunk that
   was never actually retrieved (a hallucination guard - see
   _parse_llm_response).
"""

from __future__ import annotations

import json

from pydantic import ValidationError

from brokerage_assistant.config.loader import AppConfig, load_config
from brokerage_assistant.generation.logging_utils import log_query_and_answer
from brokerage_assistant.generation.prompt import build_prompt
from brokerage_assistant.ingestion.chunking import Chunk
from brokerage_assistant.llm.gemini_client import generate_text
from brokerage_assistant.llm.json_utils import strip_code_fence
from brokerage_assistant.llm.retry import GeminiCallFailed, call_with_retry
from brokerage_assistant.retrieval.pipeline import RetrievalPipeline
from brokerage_assistant.schemas.answer import Citation, GroundedAnswer

ABSTENTION_MESSAGE = (
    "The corpus does not contain enough information to answer this question with confidence. "
    "This assistant is information-only and cannot provide legal or financial advice; please "
    "consult Northbridge Securities support or the relevant policy document directly."
)


def _abstain() -> GroundedAnswer:
    return GroundedAnswer(
        answer=ABSTENTION_MESSAGE,
        citations=[],
        applicable_clause=None,
        threshold_or_timeline=None,
        required_action=None,
        confidence="none",
        abstained=True,
    )


def _parse_llm_response(raw: str, retrieved: list[Chunk]) -> GroundedAnswer:
    """Parse and validate Gemini's JSON response, dropping any citation that doesn't
    match a chunk that was actually retrieved (a hallucinated doc_id/clause_id pair).
    If every citation turns out hallucinated, the answer is forced into abstention -
    AC-02 requires a *real* citation, not just the model's claim of one."""
    parsed = json.loads(strip_code_fence(raw))
    retrieved_by_key = {(c.doc_id, c.clause_id): c for c in retrieved}

    valid_citations: list[Citation] = []
    for raw_citation in parsed.get("citations", []):
        chunk = retrieved_by_key.get((raw_citation.get("doc_id"), raw_citation.get("clause_id")))
        if chunk is not None:
            valid_citations.append(
                Citation(
                    doc_id=chunk.doc_id,
                    clause_id=chunk.clause_id,
                    doc_title=chunk.doc_title,
                    clause_title=chunk.clause_title,
                )
            )

    abstained = bool(parsed.get("abstained", False)) or not valid_citations

    if abstained:
        return _abstain()

    return GroundedAnswer(
        answer=parsed.get("answer", ""),
        citations=valid_citations,
        applicable_clause=parsed.get("applicable_clause"),
        threshold_or_timeline=parsed.get("threshold_or_timeline"),
        required_action=parsed.get("required_action"),
        confidence=parsed.get("confidence") or "low",
        abstained=False,
    )


def generate_answer(
    query: str, pipeline: RetrievalPipeline, config: AppConfig | None = None
) -> GroundedAnswer:
    """Answer one user question end-to-end, grounded in the corpus (AC-02, AC-05, AC-06)."""
    config = config or load_config()

    scored = pipeline.retrieve_with_scores(query)
    if not scored or scored[0][1] < config.retrieval.min_rerank_score:
        answer = _abstain()
        log_query_and_answer(query, answer)
        return answer

    retrieved = [chunk for chunk, _ in scored]
    prompt = build_prompt(query, retrieved)
    generation_config = config.generation

    try:
        raw = call_with_retry(
            lambda: generate_text(
                prompt, generation_config.model_name, generation_config.timeout_seconds
            ),
            max_retries=generation_config.max_retries,
            backoff_seconds=generation_config.backoff_seconds,
        )
        answer = _parse_llm_response(raw, retrieved)
    except (GeminiCallFailed, json.JSONDecodeError, ValidationError, AttributeError):
        answer = _abstain()

    log_query_and_answer(query, answer)
    return answer
