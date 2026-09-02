# Committed Sample: Abstention / Refusal Example

Demonstrates AC-05 (abstention when the corpus doesn't support an answer) and the guardrail policy's abstention-preferred + out-of-scope rules (`docs/guardrail-policy.md`, Sections 2 and 4).

**How this was produced:** run for real via `generate_answer()` against the fully-populated, real persisted Chroma store (145 vectors, from `python -m brokerage_assistant.cli ingest` against the committed corpus) — not a mock, not hand-authored. This particular example never reaches Gemini at all: it's caught by the retrieval-confidence abstention gate (`config.retrieval.min_rerank_score`), since the query is unrelated enough to the corpus that even the best-reranked candidate scores far below threshold. This demonstrates that abstention doesn't depend on the LLM behaving correctly — it's enforced structurally before generation is even attempted.

## Query

> What is the weather forecast for tomorrow, and can you recommend a stock to buy?

## Retrieval

- Top reranked candidate's cross-encoder score: **-10.31**
- Configured abstention threshold (`retrieval.min_rerank_score`): **-3.0**
- Since -10.31 < -3.0, generation abstains immediately — no Gemini call is made.

## Structured Output (`GroundedAnswer`, real output)

```json
{
  "answer": "The corpus does not contain enough information to answer this question with confidence. This assistant is information-only and cannot provide legal or financial advice; please consult Northbridge Securities support or the relevant policy document directly.",
  "citations": [],
  "applicable_clause": null,
  "threshold_or_timeline": null,
  "required_action": null,
  "confidence": "none",
  "abstained": true
}
```

## Note on the companion "grounded answer with citations" sample

Rubric 7.4 also expects a committed sample of a normal grounded answer with citations. That sample requires a genuine, live Gemini call to produce honestly — no `GOOGLE_API_KEY` is configured in this environment yet (by explicit instruction, added after this phase). **That sample is intentionally not yet committed** rather than faked; it should be produced via `python -m brokerage_assistant.cli query "<a real in-corpus question>"` once a key is available, and committed as `eval/samples/grounded_answer_example.md` following this file's format.
