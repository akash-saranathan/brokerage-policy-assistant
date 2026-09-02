# Cost & Latency Notes (NFR-07)

Concept-level estimate for a representative query, as required by NFR-07 — no formal benchmarking was run; this uses real timing data already collected during Phase 4's evaluation runs (`logs/app.log`, latency logging added in `generate.py`/`query_transform.py`) plus published Gemini Lite-tier pricing characteristics.

## Latency

A representative question through the full pipeline (query transform → hybrid retrieval → rerank → generation) breaks down roughly as:

| Stage | Typical time | Notes |
|---|---|---|
| Query transformation (Gemini call) | ~0.5-1.5s | One Gemini call; falls back to a local rule-based path (near-instant) on failure (NFR-05) |
| BM25 + semantic retrieval | <0.1s | Fully local, no API calls |
| Cross-encoder reranking | <0.5s | Fully local, ~20-40 candidates scored |
| Generation (Gemini call) | ~1-8s, averaging ~4s | Measured directly from Phase 4's `logs/app.log`: 17 real generation calls ranged 1.1s-7.7s, mean ≈ 3.9s |
| **Total, typical case** | **~2-10s** | Dominated by the two Gemini calls; local retrieval/reranking is comparatively instant |

**A caveat worth stating plainly:** during heavy, back-to-back evaluation load (RAGAS judging fires many closely-spaced calls), a small number of individual calls spiked to 20-80 seconds, apparently from free-tier rate-limit backoff rather than typical single-query latency. A one-off interactive query (the representative case this note is about) shouldn't hit that pattern, but it's a real, observed tail worth knowing about if this were ever run under sustained concurrent load.

## Cost

Both `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` are Gemini's Lite tier — the lowest-cost tier, priced per-token at a fraction of a cent per typical call. Based on this pipeline's actual prompt construction (`generation/prompt.py::build_prompt()`):

- **Input per generation call:** guardrail system instructions (~300 words) + up to 5 retrieved clauses (~40-90 words each, per `configs/config.yaml`'s `retrieval.top_k`) + the question ≈ 500-900 words, roughly 700-1200 tokens.
- **Output per generation call:** structured JSON answer (answer text, citations, applicable clause, threshold/timeline, required action, confidence) — typically 80-200 words, roughly 100-300 tokens.
- **Query transformation call:** much smaller — a short prompt, response is just a JSON array of rewritten query strings, well under 200 tokens combined.

At Lite-tier per-token pricing, a single end-to-end query (one query-transform call + one generation call) costs a small fraction of a cent. This project ran comfortably within Google's free tier throughout development and evaluation (500 requests/day per Lite model — Phase 4's two full 22-question evaluation runs, including all RAGAS judge calls, together used under 300 requests per model, well inside that daily allowance).

**Note on precision:** exact current per-token rates aren't re-verified here — this note gives the order of magnitude (sub-cent per query, Lite-tier pricing) rather than a currently-accurate dollar figure. Check [ai.google.dev/pricing](https://ai.google.dev/pricing) for current rates before using this for actual budgeting.
