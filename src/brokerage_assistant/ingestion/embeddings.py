"""Local Sentence-Transformers embedding wrapper.

No API calls here or anywhere in ingestion/retrieval - embeddings run
entirely locally per the fixed stack (docs/embedding-selection.md).
Gemini is only used later, in generation and evaluation.
"""

from __future__ import annotations

from functools import lru_cache

from sentence_transformers import SentenceTransformer


@lru_cache(maxsize=None)
def _load_model(model_name: str) -> SentenceTransformer:
    return SentenceTransformer(model_name)


def embed_texts(texts: list[str], model_name: str) -> list[list[float]]:
    """Embed a batch of texts with the configured local Sentence-Transformers model."""
    if not texts:
        return []
    model = _load_model(model_name)
    return model.encode(texts, show_progress_bar=False, convert_to_numpy=True).tolist()
