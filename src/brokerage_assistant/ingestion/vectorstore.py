"""Persisted Chroma vector store wrapper with idempotent upsert (AC-01)."""

from __future__ import annotations

from pathlib import Path

import chromadb

from brokerage_assistant.ingestion.chunking import Chunk


class VectorStore:
    """Thin wrapper around a persisted Chroma collection, keyed by deterministic chunk_id."""

    def __init__(self, persist_directory: Path, collection_name: str) -> None:
        persist_directory.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(persist_directory))
        self._collection = self._client.get_or_create_collection(name=collection_name)

    def upsert_chunks(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        """Upsert by chunk_id. Re-running ingestion on unchanged chunks does not add new
        vectors or duplicate existing ones (AC-01: idempotent, re-runnable)."""
        if not chunks:
            return
        self._collection.upsert(
            ids=[c.chunk_id for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[
                {
                    "doc_id": c.doc_id,
                    "doc_type": c.doc_type,
                    "doc_title": c.doc_title,
                    "clause_id": c.clause_id,
                    "clause_title": c.clause_title,
                    "source_path": c.source_path,
                }
                for c in chunks
            ],
        )

    def count(self) -> int:
        return self._collection.count()

    def query(self, embedding: list[float], top_k: int) -> dict:
        """Return Chroma's raw nearest-neighbor result for a single query embedding."""
        return self._collection.query(query_embeddings=[embedding], n_results=top_k)
