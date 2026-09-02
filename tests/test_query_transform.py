"""Tests for query transformation (AC-07): Gemini-based primary path with a
local rule-based fallback (NFR-05)."""

from __future__ import annotations

import os

import pytest

from brokerage_assistant.config.loader import QueryTransformConfig
from brokerage_assistant.retrieval import query_transform as qt

_TEST_CONFIG = QueryTransformConfig(
    model_name="gemini-3.6-flash",
    timeout_seconds=15,
    max_retries=1,
    backoff_seconds=0.01,
)


# --- Rule-based fallback (no API calls, always runs) ---------------------


def test_single_part_query_is_not_split() -> None:
    query = "What is the margin requirement for index futures?"
    assert qt.decompose(query) == [query]


def test_multi_part_query_is_decomposed() -> None:
    parts = qt.decompose("What is the STT on equity delivery and what is the DP charge?")
    assert len(parts) == 2


def test_known_acronym_is_expanded() -> None:
    expanded = qt.expand_acronyms("What is the margin for F&O positions?")
    assert "futures and options" in expanded.lower()


def test_unknown_terms_left_unchanged() -> None:
    query = "What is the settlement cycle for equity delivery?"
    assert qt.expand_acronyms(query) == query


def test_fallback_combines_decomposition_and_expansion() -> None:
    result = qt.transform_query_fallback("What is the KYC requirement and what is the STT rate?")
    assert len(result) == 2
    assert any("know your customer" in r.lower() for r in result)
    assert any("securities transaction tax" in r.lower() for r in result)


# --- Fallback trigger on LLM failure (no real API call, path is forced to fail) ---


def test_fallback_triggers_when_llm_path_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    """NFR-05: if the Gemini call fails on every retry, transform_query() must
    return the same result as the local rule-based fallback, not raise."""

    def _always_fails(*args: object, **kwargs: object) -> list[str]:
        raise RuntimeError("simulated Gemini outage")

    monkeypatch.setattr(qt, "transform_query_via_llm", _always_fails)

    query = "What is the KYC requirement and what is the STT rate?"
    result = qt.transform_query(query, _TEST_CONFIG)

    assert result == qt.transform_query_fallback(query)


# --- Real LLM path: genuine ambiguity a rule-based splitter can't handle ---


@pytest.mark.skipif(
    not os.environ.get("GOOGLE_API_KEY"),
    reason="requires a real GOOGLE_API_KEY to call Gemini",
)
def test_llm_path_handles_genuinely_ambiguous_single_clause_query() -> None:
    """AC-07: a single-clause but ambiguous question (no 'and', nothing to split on)
    should still be usefully rewritten - this is exactly what the rule-based fallback
    cannot do, since there is no conjunction to split on and no acronym to expand."""
    query = "What happens if I don't settle up in time?"

    result = qt.transform_query(query, _TEST_CONFIG)
    print(f"\nOriginal query: {query!r}\nTransformed query: {result!r}")

    assert len(result) >= 1
    # A rule-based split would return the query completely unchanged; the LLM path
    # should have rewritten it into more specific, retrieval-ready phrasing.
    assert result != [query]
