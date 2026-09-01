# Embedding Model Selection

**Chosen model: `BAAI/bge-small-en-v1.5`** (Sentence-Transformers, local, 384 dimensions, ~133M parameters).

## Candidates Considered

| Model | Dimensions | Params | MTEB Retrieval (avg) | Notes |
|---|---|---|---|---|
| `sentence-transformers/all-MiniLM-L6-v2` | 384 | ~22M | ~41-42 | Fastest, smallest; noticeably weaker retrieval quality than BGE/E5 at this size class |
| **`BAAI/bge-small-en-v1.5`** | **384** | **~133M** | **~51-52** | Strong retrieval score for its size; same 384-dim footprint as MiniLM at meaningfully better quality |
| `intfloat/e5-base-v2` | 768 | ~110M | ~50-51 | Comparable quality to bge-small, but double the vector dimensionality and storage/compute cost, with no clear retrieval-quality win over bge-small on the MTEB retrieval subset |
| `BAAI/bge-base-en-v1.5` | 768 | ~438M | ~53-54 | Best raw retrieval quality of the four, but 768-dim vectors and a 3x larger model, for a ~2 point MTEB gain over bge-small |

(MTEB retrieval-subset averages as reported on the public MTEB leaderboard; used here as a relative ranking signal for model selection, not re-benchmarked against this corpus.)

## Rationale

This corpus is small (35 documents, ~130 clause-level chunks) and every chunk is short (25-90 words - see `docs/business-case.md`). The retrieval-quality ceiling that matters here is distinguishing between clauses that are topically close but substantively different (e.g. MFO-01 initial margin vs MFO-02 exposure margin vs MFO-06 SPAN methodology), not handling long, noisy documents - so a mid-tier, well-regarded retrieval model is enough, and the marginal quality gain from a larger model is not worth its cost here:

- **vs `all-MiniLM-L6-v2`:** MiniLM is faster and smaller, but the ~10-point MTEB retrieval gap is large enough to plausibly cost real recall on this domain's easily-confused, closely related clauses (see the margin-policy example above). Since the whole corpus fits comfortably in memory and re-embeds in seconds either way, MiniLM's speed advantage doesn't offset its quality gap.
- **vs `e5-base-v2`:** e5-base matches bge-small's retrieval quality but doubles vector dimensionality (768 vs 384), which doubles Chroma storage and distance-computation cost for no measurable retrieval benefit on the MTEB ranking - a straight loss on the cost/quality trade-off.
- **vs `bge-base-en-v1.5`:** bge-base is the strongest of the four, but at 3x the parameter count and double the dimensionality for roughly a 2-point MTEB gain. On a 35-document corpus that fusion (BM25 + semantic, Phase 2) and reranking (Phase 2) will already sharpen considerably, that gain is unlikely to be distinguishable in the RAGAS context-precision/recall metrics (Phase 4), and is not worth the extra compute for a project that must also run comfortably on a laptop within a 15-hour build budget.

`bge-small-en-v1.5` sits at the point on this trade-off curve where retrieval quality is close to the best available option, at the same dimensionality/storage cost as the cheapest option - the dominant choice for this corpus size and this domain's need to distinguish closely related clauses.
