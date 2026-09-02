"""Typed loader for configs/config.yaml (NFR-04: externalized configuration)."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "configs" / "config.yaml"


class CorpusConfig(BaseModel):
    path: str


class ChunkingConfig(BaseModel):
    strategy: str
    max_chunk_words: int


class EmbeddingConfig(BaseModel):
    model_name: str
    dimensions: int


class VectorStoreConfig(BaseModel):
    backend: str
    persist_directory: str
    collection_name: str


class RetrievalConfig(BaseModel):
    top_k: int
    bm25_top_k: int
    semantic_top_k: int
    rrf_k: int
    reranker_model: str
    min_rerank_score: float


class QueryTransformConfig(BaseModel):
    model_name: str
    timeout_seconds: float
    max_retries: int
    backoff_seconds: float


class GenerationConfig(BaseModel):
    model_name: str
    timeout_seconds: float
    max_retries: int
    backoff_seconds: float


class AppConfig(BaseModel):
    corpus: CorpusConfig
    chunking: ChunkingConfig
    embedding: EmbeddingConfig
    vector_store: VectorStoreConfig
    retrieval: RetrievalConfig
    query_transform: QueryTransformConfig
    generation: GenerationConfig

    def resolve_path(self, relative: str) -> Path:
        """Resolve a config-relative path (e.g. corpus.path) against the project root."""
        return PROJECT_ROOT / relative


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> AppConfig:
    """Load and validate configs/config.yaml into a typed AppConfig."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    return AppConfig.model_validate(raw)
