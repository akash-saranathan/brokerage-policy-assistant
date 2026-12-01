# Acceptance Criteria

Testable form of AC-01 through AC-10 (derived from the original assignment brief, which is not included in this repository). Each criterion is referenced by its AC-NN id in at least one test (`tests/`) or eval-set entry (`eval/golden_set.json`), per the AC-Traceability Rule.

## AC-01 — Idempotent corpus ingestion

**Given** the synthetic corpus under `corpus/` (30-40 clause-numbered documents across 5 categories)
**When** the ingestion pipeline (`brokerage_assistant.ingestion`) is run against a persisted Chroma vector store
**Then** every document is chunked, embedded, and indexed with metadata (source doc, section/clause id, doc type)
**And** running ingestion a second time against the same store does not change the vector count (idempotent, re-runnable).

*Covered by:* `tests/test_ingestion.py`

## AC-02 — Grounded answers with citations

**Given** a natural-language question in scope of the corpus
**When** the assistant answers it
**Then** the answer is grounded only in retrieved corpus content
**And** it carries at least one clause-level citation (document id + clause id).

*Covered by:* `tests/test_generation.py`, `eval/golden_set.json`

## AC-03 — Hybrid retrieval with fusion

**Given** a query
**When** retrieval runs
**Then** results come from both a BM25 lexical search and a semantic (vector) search over the same corpus
**And** the two result sets are fused (Reciprocal Rank Fusion) into a single ranked list before generation.

*Covered by:* `tests/test_retrieval.py`

## AC-04 — Reranking

**Given** the fused candidate set from AC-03
**When** the top-K is selected for the generator
**Then** candidates are reranked by a cross-encoder (or hosted reranker) rather than passed through in fusion order.

*Covered by:* `tests/test_retrieval.py`

## AC-05 — Abstention on unsupported questions

**Given** a question the corpus does not contain sufficient information to answer
**When** the assistant processes it
**Then** it returns an explicit abstention / low-confidence response
**And** it does not fabricate an answer.

*Covered by:* `tests/test_generation.py`, `eval/samples/` (committed refusal example), `eval/golden_set.json`

## AC-06 — Validated structured output

**Given** any answer the assistant returns
**When** the response is inspected
**Then** it validates against the Pydantic/JSON schema: answer text, citations, applicable rule/policy clause, any threshold/timeline, required action, and a confidence/grounding indicator.

*Covered by:* `tests/test_generation.py`

## AC-07 — Query transformation

**Given** a multi-part or ambiguous question
**When** it reaches the retrieval stage
**Then** it has first been rewritten, expanded, or decomposed into a form better suited to retrieval.

*Covered by:* `tests/test_retrieval.py`

## AC-08 — Golden evaluation set

**Given** the need to measure retrieval and generation quality
**When** the golden set is inspected
**Then** it contains at least 20 questions, each with a reference answer and/or expected supporting context, committed at `eval/golden_set.json`, with a re-runnable scoring script (`eval/run_eval.py`).

*Covered by:* `eval/golden_set.json`, `eval/run_eval.py`

## AC-09 — RAGAS metrics committed

**Given** the golden set and a working pipeline
**When** `eval/run_eval.py` is run
**Then** context precision, context recall, faithfulness, and answer relevancy are computed via RAGAS
**And** the numeric results are committed as a report artifact under `eval/reports/`.

*Covered by:* `eval/run_eval.py`, `eval/reports/`

## AC-10 — Two-model comparison

**Given** two candidate Gemini models as the systems under test, each scored via RAGAS using a Gemini judge model
**When** both are run against the same golden set
**Then** their RAGAS metrics are compared side by side
**And** a written selection rationale is committed at `docs/model-comparison.md`, including which judge model scored each run.

*Covered by:* `eval/run_eval.py`, `docs/model-comparison.md`
