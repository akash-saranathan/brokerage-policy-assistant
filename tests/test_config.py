"""Tests for configs/config.yaml loading. Covers NFR-04 (externalized configuration)."""

from __future__ import annotations

from brokerage_assistant.config.loader import load_config


def test_config_loads_and_validates() -> None:
    config = load_config()

    assert config.chunking.strategy == "clause"
    assert config.chunking.max_chunk_words > 0
    assert config.embedding.model_name
    assert config.vector_store.backend == "chroma"
    assert config.retrieval.top_k > 0
    assert config.query_transform.model_name
    assert config.query_transform.max_retries >= 0
