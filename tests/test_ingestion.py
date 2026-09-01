"""Tests for the ingestion pipeline. Covers AC-01 (idempotent, re-runnable ingestion)."""

from __future__ import annotations

from pathlib import Path

import pytest

from brokerage_assistant.config.loader import AppConfig, load_config
from brokerage_assistant.ingestion.ingest import run_ingestion
from brokerage_assistant.ingestion.parser import parse_corpus

EXPECTED_DOC_TYPES = {
    "rulebook",
    "margin_fo_policy",
    "settlement_procedures",
    "account_terms",
    "fees_schedule",
}


@pytest.fixture()
def isolated_config(tmp_path: Path) -> AppConfig:
    """The real corpus and embedding model, but a throwaway temp-dir vector store."""
    config = load_config()
    return config.model_copy(
        update={
            "vector_store": config.vector_store.model_copy(
                update={"persist_directory": str(tmp_path / "chroma")}
            )
        }
    )


def test_ingestion_is_idempotent(isolated_config: AppConfig) -> None:
    """AC-01: running ingestion twice against the same store must not duplicate vectors."""
    first_count = run_ingestion(isolated_config)
    second_count = run_ingestion(isolated_config)

    assert first_count > 0
    assert second_count == first_count


def test_ingestion_indexes_every_corpus_category(isolated_config: AppConfig) -> None:
    """AC-01: ingestion must cover all five corpus categories, not just a subset."""
    corpus_dir = isolated_config.resolve_path(isolated_config.corpus.path)
    clauses = parse_corpus(corpus_dir)

    assert {c.doc_type for c in clauses} == EXPECTED_DOC_TYPES
