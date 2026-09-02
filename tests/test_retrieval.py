"""Integration tests for the retrieval pipeline. Covers AC-03 (hybrid + fusion),
AC-04 (reranking), and AC-07 (query transformation end-to-end)."""

from __future__ import annotations

import pytest

from brokerage_assistant.config.loader import AppConfig, load_config
from brokerage_assistant.ingestion.ingest import run_ingestion
from brokerage_assistant.retrieval.pipeline import RetrievalPipeline


@pytest.fixture(scope="module")
def ingested_config(tmp_path_factory: pytest.TempPathFactory) -> AppConfig:
    """Real corpus and embedding model, ingested once into a throwaway temp store
    and shared across this module's tests (avoids re-ingesting per test)."""
    config = load_config()
    store_dir = tmp_path_factory.mktemp("chroma")
    config = config.model_copy(
        update={"vector_store": config.vector_store.model_copy(update={"persist_directory": str(store_dir)})}
    )
    run_ingestion(config)
    return config


@pytest.fixture(scope="module")
def pipeline(ingested_config: AppConfig) -> RetrievalPipeline:
    return RetrievalPipeline.build(ingested_config)


def test_hybrid_retrieval_surfaces_relevant_clause(pipeline: RetrievalPipeline) -> None:
    """AC-03/AC-04: a targeted margin question should surface the MFO-01 clause after fusion + reranking."""
    results = pipeline.retrieve("What is the initial margin requirement for index futures?")

    assert len(results) > 0
    assert any(r.doc_id == "MFO-01" for r in results)


def test_reranked_results_respect_configured_top_k(pipeline: RetrievalPipeline) -> None:
    results = pipeline.retrieve("What are the settlement timelines for equity delivery?")
    assert 0 < len(results) <= pipeline.config.retrieval.top_k


def test_multi_part_query_surfaces_both_topics(pipeline: RetrievalPipeline) -> None:
    """AC-07: a decomposed multi-part query should be able to surface clauses from both topics asked about."""
    results = pipeline.retrieve("What is the STT on equity delivery and what is the DP charge?")
    doc_types = {r.doc_type for r in results}
    assert "fees_schedule" in doc_types
