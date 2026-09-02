# Brokerage Rules & Trading Policy Assistant

A Retrieval-Augmented Generation (RAG) assistant that answers questions about a brokerage's trading rules, margin/F&O policy, settlement procedures, account terms, and fees — grounded strictly in a synthetic document corpus, with clause-level citations on every answer, and mandatory abstention whenever the corpus doesn't support a confident answer.

Support and trading-operations staff need fast, checkable answers to policy questions without personally memorizing every rulebook clause, and a wrong-but-plausible-sounding answer is worse than no answer at all — so this system is built around two guarantees: every claim traces back to a specific clause (`doc_id` + `clause_id`), and when the corpus genuinely doesn't cover a question, it says so explicitly rather than guessing. See [`docs/business-case.md`](docs/business-case.md) for the full problem statement, target users, and success metrics, and [`specs/acceptance-criteria.md`](specs/acceptance-criteria.md) for the testable acceptance criteria (AC-01 through AC-10) this build satisfies.

## Architecture

```
corpus/ (35 synthetic docs)
    |
    v
[ Ingestion ]  chunk (clause-based) -> embed (local BGE model) -> persist (Chroma)
    |
    v
[ Retrieval ]  query transform (Gemini) -> BM25 + semantic search -> RRF fusion -> cross-encoder rerank
    |
    v
[ Generation ] confidence gate -> guardrail prompt -> Gemini -> validate & cite -> structured answer or abstain
    |
    v
[ Evaluation ] RAGAS (context precision/recall, faithfulness, answer relevancy) over a 22-question golden set
```

- **Ingestion** (`src/brokerage_assistant/ingestion/`) — parses the corpus's numbered clauses, chunks clause-by-clause (not fixed-size, so a chunk is never a half-sentence or two unrelated rules mashed together), embeds locally with `BAAI/bge-small-en-v1.5`, and persists to a Chroma vector store — idempotent, re-runnable without duplicating vectors (AC-01).
- **Retrieval** (`src/brokerage_assistant/retrieval/`) — rewrites/decomposes the incoming question with Gemini (falls back to a local rule-based splitter if that call fails), searches both BM25 (lexical) and the vector store (semantic) in parallel, fuses the two ranked lists with Reciprocal Rank Fusion, then reranks the fused candidates with a cross-encoder for the final top-K (AC-03, AC-04, AC-07).
- **Generation** (`src/brokerage_assistant/generation/`) — gates on retrieval confidence before even calling Gemini (a hard safety net against fabrication), builds a guardrail-enforcing prompt, calls Gemini, and validates every returned citation against what was actually retrieved — any hallucinated citation is dropped, and an answer with zero surviving citations is forced into abstention (AC-02, AC-05, AC-06).
- **Evaluation** (`eval/`) — a resumable RAGAS harness scores generation quality against a 22-question golden set spanning all 5 corpus categories, including a two-model comparison and a failure-taxonomy analysis (AC-08, AC-09, AC-10).

## Prerequisites

- **Python 3.11+**
- A **Google Gemini API key** — get one free at [aistudio.google.com/apikey](https://aistudio.google.com/apikey). Local embeddings and retrieval never call any API; only query transformation, generation, and evaluation need this key (NFR-01: no key is ever committed — see [Secrets & Configuration](#secrets--configuration) below).

## Quick-Start

```bash
# 1. Set up a virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\activate          # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -e ".[dev]"

# 2. Configure your API key
cp .env.example .env
# then edit .env and set GOOGLE_API_KEY=<your real key>

# 3. Ingest the corpus (chunks, embeds, and persists all 35 documents into Chroma)
make ingest

# 4. Ask a question
make query Q="What is the settlement cycle for equity delivery trades?"

# 5. Run the evaluation harness against the golden set (NFR-02: single documented command)
make eval MODEL=gemini-3.5-flash-lite JUDGE=gemini-3.1-flash-lite

# 6. Launch the manual-testing chat UI
make ui
```

Run `make test` for the automated test suite, `make lint`/`make format` for `ruff`/`black`.

## Project Structure

```
corpus/                  35 synthetic policy documents, 5 categories (rulebook, margin_fo_policy,
                          settlement_procedures, account_terms, fees_schedule)
configs/config.yaml       every tunable parameter (chunk size, top-K, RRF weights, thresholds,
                          reranker/model names) - nothing hard-coded (NFR-04)
src/brokerage_assistant/
    ingestion/            parse -> chunk -> embed -> persist
    retrieval/             query transform, BM25, semantic search, fusion, reranking
    generation/            guardrail prompt, Gemini call, structured-output validation, logging
    llm/                   shared Gemini client + retry/backoff wrapper (NFR-05)
    config/, schemas/      typed config loader, Pydantic answer schema
    cli.py                 `ingest` / `query` / (eval via eval/run_eval.py) subcommands
app/streamlit_app.py       manual-testing chat UI (not the formal graded interface deliverable)
eval/
    golden_set.json        22-question evaluation set (AC-08)
    run_eval.py             resumable RAGAS harness (AC-09, AC-10, NFR-05)
    reports/                committed RAGAS results, per-run summaries, failure-taxonomy analysis
    samples/                committed example outputs: a grounded answer and an abstention
docs/                     business case, guardrail policy, embedding selection, model comparison,
                          cost/latency notes
specs/acceptance-criteria.md   AC-01..AC-10 in testable Given/When/Then form
tests/                    pytest suite, mirrors src/ layout
```

## Key Results

Full detail in [`eval/reports/run1_gemini-3.5-flash-lite.md`](eval/reports/run1_gemini-3.5-flash-lite.md), [`eval/reports/run2_gemini-3.1-flash-lite.md`](eval/reports/run2_gemini-3.1-flash-lite.md), and the failure-taxonomy analysis at [`eval/reports/failure_taxonomy.md`](eval/reports/failure_taxonomy.md).

RAGAS scores over the 20 answerable golden-set questions (2 abstention questions scored separately — RAGAS's standard metrics aren't designed to score refusal responses, see the reports for why):

| Metric | `gemini-3.5-flash-lite` | `gemini-3.1-flash-lite` |
|---|---|---|
| Context Precision | 0.645 | 0.824 |
| Context Recall | **0.900** | **0.900** |
| Faithfulness | 0.943 | 0.958 |
| Answer Relevancy | 0.863 | 0.861 |

- **Abstention correctness (AC-05): 44/44** across both full runs — every answerable question was answered, both genuinely out-of-scope questions were correctly refused, no false positives or negatives either way.
- **Context recall — the one metric proven judge-independent by a full 22-question judge-swap comparison — is identical between both models.** The precision gap above is traced to a judge-scoring instability on multi-fact questions, not a real quality difference; see [`docs/model-comparison.md`](docs/model-comparison.md) for the full analysis and selection rationale (recommendation: retain `gemini-3.5-flash-lite` as the primary generation model — no quality-driven reason to switch was found).
- **Two confirmed, root-caused retrieval gaps** (vocabulary mismatches between question phrasing and corpus wording, on 2 of 22 questions) — zero confirmed grounding or synthesis failures across all 44 scored answers.

## Secrets & Configuration

- No API key or secret is ever committed. `.env` is git-ignored (see `.gitignore`); `.env.example` holds placeholder values only, and is kept up to date with every model name actually used in this project (`GEMINI_GENERATION_MODEL`, `GEMINI_JUDGE_MODEL`, `GEMINI_COMPARISON_MODEL`) (NFR-01).
- All retrieval and generation parameters live in `configs/config.yaml`, never hard-coded inline (NFR-04).
- The corpus is 100% synthetic — no real client, account, trade, or organizational data (NFR-03); see `docs/business-case.md`'s Corpus Description.

## Further Reading

- [`docs/business-case.md`](docs/business-case.md) — problem, target users, corpus description, guardrails, success metrics.
- [`docs/guardrail-policy.md`](docs/guardrail-policy.md) — the citation-required / abstention-preferred / information-only / out-of-scope policy this system enforces.
- [`docs/embedding-selection.md`](docs/embedding-selection.md) — why `BAAI/bge-small-en-v1.5`, compared against 3 alternatives.
- [`docs/model-comparison.md`](docs/model-comparison.md) — the two-model comparison and generation-model selection rationale (AC-10).
- [`docs/cost-latency-notes.md`](docs/cost-latency-notes.md) — concept-level cost/latency estimate (NFR-07).
- [`eval/reports/failure_taxonomy.md`](eval/reports/failure_taxonomy.md) — retrieval vs. grounding vs. synthesis failure analysis.
- [`docs/screenshots/snippets.md`](docs/screenshots/snippets.md) — UI screenshots (grounded answer, abstention, multi-part question) captured from the manual-testing UI (`make ui`), with the question asked and why each is relevant.

## Status

All 5 build phases complete: Foundation & Corpus, Retrieval Engine, Grounded Generation, Evaluation Harness, and this Interface & Hygiene wrap-up.
