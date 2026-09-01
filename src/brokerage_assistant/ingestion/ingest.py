"""Ingestion pipeline entry point: parse -> chunk -> embed -> persist (AC-01).

Re-runnable and idempotent: chunks are upserted by a deterministic
chunk_id (doc_id:clause_id - see chunking.py), so running this twice
against the same persisted store does not change the vector count.
"""

from __future__ import annotations

from brokerage_assistant.config.loader import AppConfig, load_config
from brokerage_assistant.ingestion.chunking import chunk_clauses
from brokerage_assistant.ingestion.embeddings import embed_texts
from brokerage_assistant.ingestion.parser import parse_corpus
from brokerage_assistant.ingestion.vectorstore import VectorStore


def run_ingestion(config: AppConfig | None = None) -> int:
    """Run the full ingestion pipeline. Returns the resulting vector count."""
    config = config or load_config()

    corpus_dir = config.resolve_path(config.corpus.path)
    clauses = parse_corpus(corpus_dir)
    chunks = chunk_clauses(clauses)

    embeddings = embed_texts([c.text for c in chunks], config.embedding.model_name)

    store = VectorStore(
        persist_directory=config.resolve_path(config.vector_store.persist_directory),
        collection_name=config.vector_store.collection_name,
    )
    store.upsert_chunks(chunks, embeddings)
    return store.count()


if __name__ == "__main__":
    result_count = run_ingestion()
    print(f"Ingested corpus: {result_count} vectors in persisted store.")
