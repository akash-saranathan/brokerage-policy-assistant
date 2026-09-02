"""Semantic (vector) retrieval over the persisted Chroma index (AC-03: hybrid retrieval, semantic half)."""

from __future__ import annotations

from dataclasses import dataclass

from brokerage_assistant.config.loader import AppConfig
from brokerage_assistant.ingestion.embeddings import embed_texts
from brokerage_assistant.ingestion.vectorstore import VectorStore


@dataclass(frozen=True)
class SemanticResult:
    chunk_id: str
    score: float  # higher is more similar (negated distance)


class SemanticRetriever:
    """Embeds the query with the same local model used at ingestion and searches Chroma."""

    def __init__(self, config: AppConfig) -> None:
        self._embedding_model = config.embedding.model_name
        self._store = VectorStore(
            persist_directory=config.resolve_path(config.vector_store.persist_directory),
            collection_name=config.vector_store.collection_name,
        )

    def search(self, query: str, top_k: int) -> list[SemanticResult]:
        """Return the top_k chunk ids ranked by vector similarity, best first."""
        [query_embedding] = embed_texts([query], self._embedding_model)
        raw = self._store.query(query_embedding, top_k)

        ids = raw.get("ids", [[]])[0]
        distances = raw.get("distances", [[]])[0]
        return [
            SemanticResult(chunk_id=chunk_id, score=-distance)
            for chunk_id, distance in zip(ids, distances)
        ]
