"""Retrieval pipeline: query transform -> BM25 + semantic -> RRF fusion -> rerank.

Covers AC-03 (hybrid + fusion), AC-04 (reranking), AC-07 (query transformation).
All retrieval parameters (top_k, bm25_top_k, semantic_top_k, rrf_k, reranker_model)
come from configs/config.yaml (NFR-04) - none are hard-coded here.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from brokerage_assistant.config.loader import AppConfig, load_config
from brokerage_assistant.ingestion.chunking import Chunk, chunk_clauses
from brokerage_assistant.ingestion.parser import parse_corpus
from brokerage_assistant.retrieval.bm25_retriever import BM25Retriever
from brokerage_assistant.retrieval.fusion import reciprocal_rank_fusion
from brokerage_assistant.retrieval.query_transform import transform_query
from brokerage_assistant.retrieval.reranker import rerank_with_scores
from brokerage_assistant.retrieval.semantic_retriever import SemanticRetriever

logger = logging.getLogger("brokerage_assistant.retrieval.pipeline")


@dataclass
class RetrievalPipeline:
    config: AppConfig
    chunks_by_id: dict[str, Chunk]
    bm25: BM25Retriever
    semantic: SemanticRetriever

    @classmethod
    def build(cls, config: AppConfig | None = None) -> RetrievalPipeline:
        """Build the pipeline: parse+chunk the corpus for BM25, and connect to the
        already-persisted Chroma store (see Phase 1 ingestion) for semantic search."""
        config = config or load_config()
        corpus_dir = config.resolve_path(config.corpus.path)
        chunks = chunk_clauses(parse_corpus(corpus_dir))
        return cls(
            config=config,
            chunks_by_id={c.chunk_id: c for c in chunks},
            bm25=BM25Retriever(chunks),
            semantic=SemanticRetriever(config),
        )

    def retrieve_with_scores(
        self, query: str, sub_queries: list[str] | None = None
    ) -> list[tuple[Chunk, float]]:
        """Run the full pipeline for one user query, keeping each chunk's rerank score.

        Used by generation (Phase 3) to gate on retrieval confidence before
        ever calling Gemini - see config.retrieval.min_rerank_score.

        sub_queries: pre-computed query-transform output. Callers that already
        have it (e.g. eval/run_eval.py's cross-run query-transform cache, since
        transform output depends only on the question text, not which model is
        under test) can pass it here to skip a redundant transform_query call.
        Defaults to running query transformation as normal.
        """
        retrieval_config = self.config.retrieval
        ranked_lists: list[list[str]] = []

        if sub_queries is None:
            sub_queries = transform_query(query, self.config.query_transform)
        logger.info("query transformed into %d sub-quer(y/ies): %r", len(sub_queries), sub_queries)

        for sub_query in sub_queries:
            bm25_hits = self.bm25.search(sub_query, retrieval_config.bm25_top_k)
            semantic_hits = self.semantic.search(sub_query, retrieval_config.semantic_top_k)
            ranked_lists.append([hit.chunk.chunk_id for hit in bm25_hits])
            ranked_lists.append([hit.chunk_id for hit in semantic_hits])

        fused = reciprocal_rank_fusion(ranked_lists, k=retrieval_config.rrf_k)
        candidates = [
            self.chunks_by_id[result.chunk_id]
            for result in fused
            if result.chunk_id in self.chunks_by_id
        ]

        return rerank_with_scores(
            query, candidates, retrieval_config.reranker_model, retrieval_config.top_k
        )

    def retrieve(self, query: str) -> list[Chunk]:
        """Run the full pipeline for one user query and return the final reranked chunks."""
        return [chunk for chunk, _ in self.retrieve_with_scores(query)]
