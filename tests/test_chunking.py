"""Tests for chunking.py, including the oversized-clause fallback split."""

from __future__ import annotations

from brokerage_assistant.ingestion.chunking import MAX_CHUNK_WORDS, chunk_clauses
from brokerage_assistant.ingestion.parser import Clause


def test_normal_clause_becomes_one_chunk() -> None:
    clause = Clause(
        doc_id="RB-01",
        doc_type="rulebook",
        doc_title="Test Doc",
        clause_id="RB-01.1",
        clause_title="Test Clause",
        text="A short clause well under the word limit.",
        source_path="corpus/rulebook/RB-01.md",
    )

    chunks = chunk_clauses([clause])

    assert len(chunks) == 1
    assert chunks[0].chunk_id == "RB-01:RB-01.1"
    assert chunks[0].text == clause.text


def test_oversized_clause_is_split_on_sentence_boundaries() -> None:
    long_text = " ".join(f"Sentence number {i} of the oversized clause." for i in range(1, 80))
    clause = Clause(
        doc_id="RB-99",
        doc_type="rulebook",
        doc_title="Test Doc",
        clause_id="RB-99.1",
        clause_title="Oversized Clause",
        text=long_text,
        source_path="corpus/rulebook/RB-99.md",
    )
    assert len(long_text.split()) > MAX_CHUNK_WORDS

    chunks = chunk_clauses([clause])

    assert len(chunks) > 1
    assert all(c.doc_id == "RB-99" and c.clause_id == "RB-99.1" for c in chunks)
    assert chunks[0].chunk_id == "RB-99:RB-99.1.part1"
    assert all(len(c.text.split()) <= MAX_CHUNK_WORDS for c in chunks)
