# Brokerage Rules & Trading Policy Assistant

**A grounded, citation-first Retrieval-Augmented Generation (RAG) assistant for brokerage policy questions — it answers only from the policy corpus, cites the exact clause behind every claim, and abstains when the corpus does not support an answer.**

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Retrieval](https://img.shields.io/badge/retrieval-hybrid%20BM25%20%2B%20semantic-orange)
![Evaluation](https://img.shields.io/badge/evaluated-RAGAS-purple)

---

## Table of Contents

1. [Overview](#overview)
2. [Why This Matters](#why-this-matters)
3. [Key Features](#key-features)
4. [How It Works](#how-it-works)
5. [Design Decisions](#design-decisions)
6. [Evaluation Results](#evaluation-results)
7. [Example Output](#example-output)
8. [Tech Stack](#tech-stack)
9. [Repository Structure](#repository-structure)
10. [Getting Started](#getting-started)
11. [Configuration](#configuration)
12. [Testing](#testing)
13. [Guardrails & Responsible Use](#guardrails--responsible-use)
14. [Known Limitations](#known-limitations)
15. [Documentation Index](#documentation-index)
16. [License](#license)

---

## Overview

Brokerage support and operations staff field a constant stream of questions about trading rules, margin and F&O (futures & options) policy, settlement and payout timelines, account terms, and fee schedules. Each answer lives in a specific clause of a specific policy document, and getting it wrong means giving incorrect guidance or escalating a question the rulebook already answers.

This project turns a set of clause-numbered policy documents into a question-answering assistant with two non-negotiable guarantees:

1. **Every claim is traceable.** Each answer carries one or more citations to a `doc_id` and clause id (for example `RB-01.3`), and every citation is validated against what was actually retrieved.
2. **Silence beats a guess.** When the corpus does not cover a question, the assistant says so explicitly instead of producing a plausible-sounding answer.

The corpus is entirely **synthetic** — 35 fictional policy documents describing a made-up exchange ("Meridian Exchange") and broker ("Northbridge Securities"). No real client, account, trade, or organization data is used anywhere in this repository.

## Why This Matters

| Problem with a generic chatbot | How this system addresses it |
|---|---|
| **Confident wrong answers.** A plausible but incorrect margin requirement or settlement timeline is costly. | Generation is gated on retrieval confidence, and an answer with no surviving citation is forced into abstention. |
| **Unverifiable answers.** Staff cannot check where a claim came from. | Every answer lists the `doc_id` + clause ids it relies on. Hallucinated citations are dropped before the answer is returned. |
| **Stale or invented policy.** Models answer from memory rather than the rulebook. | Answers come only from the indexed corpus. Local retrieval runs without any API call, and the model is instructed to answer only from retrieved clauses. |
| **No way to measure quality.** "It seems right" is not an evaluation. | A committed RAGAS harness scores context precision/recall, faithfulness, and answer relevancy against a 22-question golden set, with a documented failure-taxonomy analysis. |

**Target users:** front-line brokerage support staff, trading-operations staff doing day-to-day lookups, and compliance-adjacent reviewers who need to confirm after the fact that an answer was grounded in policy. Retail clients placing trades directly are out of scope. For the full problem statement, see [`docs/business-case.md`](docs/business-case.md).

## Key Features

- **Clause-level chunking** — documents are split on their numbered clauses, not fixed-size windows, so a chunk is never a half-sentence or two unrelated rules merged together.
- **Hybrid retrieval** — BM25 (lexical) and dense semantic search (local `BAAI/bge-small-en-v1.5` embeddings) run in parallel and are fused with Reciprocal Rank Fusion (RRF).
- **Cross-encoder reranking** — fused candidates are rescored with `cross-encoder/ms-marco-MiniLM-L-6-v2` for the final top-K.
- **Query transformation** — Gemini decomposes multi-part or ambiguous questions into focused sub-queries, with a local rule-based fallback if the call fails.
- **Confidence gate before generation** — if the best reranked score falls below a configurable threshold, the system abstains without calling the LLM at all.
- **Guardrail-enforcing prompt** — the model is constrained to cite, to abstain when unsupported, and to state policy rather than give advice.
- **Citation validation** — every returned citation is checked against the retrieved chunks; any that do not match are dropped.
- **Structured, validated output** — answers conform to a Pydantic schema, so the UI and the evaluation harness consume the same contract.
- **Idempotent ingestion** — re-running `make ingest` does not duplicate vectors.
- **Resumable evaluation** — the RAGAS harness can be interrupted and resumed, and supports comparing two models with a judge-swap.
- **Config-driven** — every tunable parameter (chunk size, top-K, RRF weights, thresholds, model names) lives in [`configs/config.yaml`](configs/config.yaml); nothing is hard-coded.
- **Chat UI** — a Streamlit app for manual testing (`make ui`).

## How It Works

```mermaid
flowchart LR
    A[corpus/<br/>35 clause-numbered docs] --> B[Ingestion<br/>parse → chunk by clause → embed]
    B --> C[(Chroma<br/>vector store)]
    B --> D[(BM25 index)]
    Q[User question] --> E[Query transformation<br/>Gemini, with fallback]
    E --> F[BM25 search]
    E --> G[Semantic search]
    C --> G
    D --> F
    F --> H[RRF fusion]
    G --> H
    H --> I[Cross-encoder rerank]
    I --> J{Confidence gate<br/>min rerank score}
    J -- below threshold --> X[Abstain]
    J -- passes --> K[Guardrail prompt<br/>Gemini generation]
    K --> L[Citation validation]
    L -- no surviving citation --> X
    L -- valid --> M[Structured answer<br/>+ clause citations]
```

| Stage | Module | What it does |
|---|---|---|
| Ingestion | `src/brokerage_assistant/ingestion/` | Parses numbered clauses, chunks clause-by-clause, embeds locally, persists to Chroma |
| Query transformation | `src/brokerage_assistant/retrieval/query_transform.py` | Splits a question into sub-queries with Gemini; falls back to a local splitter on failure |
| Retrieval | `src/brokerage_assistant/retrieval/` | BM25 and semantic search, RRF fusion, cross-encoder reranking |
| Generation | `src/brokerage_assistant/generation/` | Confidence gate, guardrail prompt, Gemini call, citation validation, abstention fallback |
| Evaluation | `eval/` | Resumable RAGAS harness over a golden set, with two-model comparison |

## Design Decisions

Each major choice is documented with its rationale. The short version:

- **Clause-based chunking over fixed-size chunks.** Policy text is organized by clause, and clause boundaries are the natural unit of citation. A fixed-size window would split rules mid-sentence and make citations imprecise. Oversized clauses fall back to a word-count split (`max_chunk_words: 220`).
- **Hybrid retrieval (BM25 + dense) fused with RRF.** Policy questions mix exact terms ("span margin", "T+1") with paraphrase. Lexical search catches the first, semantic search catches the second, and RRF combines them without needing to calibrate their scores against each other.
- **A local embedding model.** `BAAI/bge-small-en-v1.5` (384 dimensions) gives strong retrieval quality for its size, and embedding runs on the local machine with no API cost or data leaving the system. Alternatives were compared in [`docs/embedding-selection.md`](docs/embedding-selection.md).
- **Cross-encoder reranking.** A cross-encoder scores each query–clause pair jointly, which is more accurate than bi-encoder similarity for the final ordering. It is applied only to the small fused candidate set, which keeps latency low.
- **Abstention at two layers.** A retrieval-confidence gate blocks generation entirely when the best match is weak, and citation validation forces abstention if the model returns no valid citation. Abstention is the default when in doubt, because a wrong "I don't know" costs less than a wrong confident answer in this domain.
- **Citation validation as a hallucination guard.** The system does not trust the model's citations. It keeps only those matching a chunk that was actually retrieved.
- **Gemini for generation and query transformation, with fallbacks.** Both calls have timeouts, retries with backoff, and a defined fallback, so a transient API failure degrades to a safe result rather than an error.
- **Two-model comparison.** Generation models were compared on the same golden set with a judge-swap, so the choice rests on measured results rather than a single run.

See [`docs/guardrail-policy.md`](docs/guardrail-policy.md) for the answer policy and [`docs/model-comparison.md`](docs/model-comparison.md) for the model-selection analysis.

## Evaluation Results

Quality is measured with RAGAS over a 22-question golden set. Twenty questions are answerable and are scored with the standard RAGAS metrics. Two are out-of-scope and are scored separately for abstention correctness, because RAGAS metrics are not designed to score refusals (see the reports for details).

| Metric | `gemini-3.5-flash-lite` | `gemini-3.1-flash-lite` |
|---|---|---|
| Context Precision | 0.645 | **0.824** |
| Context Recall | **0.900** | **0.900** |
| Faithfulness | 0.943 | **0.958** |
| Answer Relevancy | 0.863 | 0.861 |

**Highlights**

- **Abstention correctness: 44 of 44** across both full runs. Every answerable question was answered, both out-of-scope questions were refused, and there were no false positives or false negatives.
- **Context recall is identical across both models** and was the one metric verified as judge-independent through a full 22-question judge-swap comparison.
- **The precision gap is attributed to judge instability on multi-fact questions**, not to a real quality difference. The recommendation is to retain `gemini-3.5-flash-lite` as the primary generation model, since no quality-driven reason to switch was found.
- **No confirmed grounding or synthesis failures** across all 44 scored answers.
- **Two confirmed retrieval gaps**, both root-caused and documented (see [Known Limitations](#known-limitations)).

Full detail is in [`eval/reports/run1_gemini-3.5-flash-lite.md`](eval/reports/run1_gemini-3.5-flash-lite.md), [`eval/reports/run2_gemini-3.1-flash-lite.md`](eval/reports/run2_gemini-3.1-flash-lite.md), and the failure analysis in [`eval/reports/failure_taxonomy.md`](eval/reports/failure_taxonomy.md).

**Latency** (from measured generation calls in the logs): a typical question takes roughly 2–10 seconds end to end. Local retrieval and reranking are fast, and the two Gemini calls dominate. See [`docs/cost-latency-notes.md`](docs/cost-latency-notes.md).

## Example Output

**Grounded answer.** Question: *"What is the base initial margin requirement for benchmark index futures positions?"*
The answer is structured and cites one clause, `MFO-01.1`, and it reports a threshold of 12% of contract value. Every field is taken directly from the retrieved clause.

**Abstention.** Question: *"Can I trade international stocks like US equities through my Northbridge Securities account?"*
The corpus covers only domestic equity, F&O, and currency derivatives, so the assistant declines instead of guessing.

**Multi-part question.** A single question about Good-Till-Date order validity and corporate actions returns one answer with two citations.

The screenshots and the reasoning behind each example are in [`docs/screenshots/snippets.md`](docs/screenshots/snippets.md). Committed text samples are in [`eval/samples/`](eval/samples/).

## Tech Stack

| Area | Technology |
|---|---|
| Language | Python 3.11+ |
| LLM orchestration | LangChain 0.3 |
| LLM | Google Gemini (generation, query transformation, judging) |
| Embeddings | `BAAI/bge-small-en-v1.5` (Sentence-Transformers, local) |
| Reranking | `cross-encoder/ms-marco-MiniLM-L-6-v2` (local) |
| Lexical retrieval | `rank-bm25` |
| Vector store | ChromaDB |
| Schemas and config | Pydantic 2, PyYAML, python-dotenv |
| Evaluation | RAGAS 0.2 |
| CLI | Typer |
| UI | Streamlit (optional `ui` extra) |
| Quality tooling | pytest, ruff, black |

## Repository Structure

```
.
├── corpus/                      35 synthetic policy documents across 5 categories
│   ├── rulebook/                exchange rulebook analogue: order types, circuit breakers, sessions
│   ├── margin_fo_policy/        span/exposure margin, MTM settlement, leverage, option writing
│   ├── settlement_procedures/   T+N settlement, pay-in/pay-out, funds timelines, auctions
│   ├── account_terms/           KYC, activation, power of attorney, dormancy, closure
│   └── fees_schedule/           brokerage, statutory charges, transaction and DP charges
├── configs/config.yaml          every tunable parameter (NFR-04)
├── src/brokerage_assistant/
│   ├── ingestion/               parse → chunk → embed → persist
│   ├── retrieval/               query transform, BM25, semantic search, fusion, reranking
│   ├── generation/              confidence gate, guardrail prompt, validation, logging
│   ├── llm/                     shared Gemini client and retry/backoff wrapper
│   ├── config/, schemas/        typed config loader and Pydantic answer schema
│   └── cli.py                   `ingest` and `query` commands
├── app/streamlit_app.py         manual-testing chat UI
├── eval/
│   ├── golden_set.json          22-question evaluation set
│   ├── run_eval.py              resumable RAGAS harness
│   ├── reports/                 committed results, run summaries, failure taxonomy
│   └── samples/                 committed example answer and abstention
├── docs/                        business case, guardrails, model and embedding decisions
├── specs/acceptance-criteria.md AC-01 to AC-10 in Given/When/Then form
├── tests/                       pytest suite, mirroring the src/ layout
├── data/chroma/                 persisted vector store (committed as build evidence)
├── logs/app.log                 runtime application log (committed as runtime evidence)
├── Makefile                     single-command entry points
└── pyproject.toml               dependencies and tool configuration
```

## Getting Started

### Prerequisites

- **Python 3.11 or newer**
- A **Google Gemini API key** from [aistudio.google.com/apikey](https://aistudio.google.com/apikey). Only query transformation, generation, and evaluation need it. Local embedding and retrieval make no API calls.

### 1. Clone and install

```bash
git clone https://github.com/akash-saranathan/brokerage-policy-assistant.git
cd brokerage-policy-assistant
python -m venv .venv
.venv\Scripts\activate            # Windows
# source .venv/bin/activate       # macOS / Linux

pip install -e ".[dev]"           # add ,ui for the Streamlit chat UI
```

### 2. Configure your API key

```bash
cp .env.example .env
# then edit .env and set GOOGLE_API_KEY to your key
```

`.env` is git-ignored. Never commit a real key. `.env.example` holds placeholders only.

### 3. Ingest the corpus

```bash
make ingest
```

This chunks, embeds, and persists all 35 documents into Chroma. It is idempotent, so re-running it does not duplicate vectors.

### 4. Ask a question

```bash
make query Q="What is the settlement cycle for equity delivery trades?"
```

### 5. Run the evaluation

```bash
make eval MODEL=gemini-3.5-flash-lite JUDGE=gemini-3.1-flash-lite
```

### 6. Launch the chat UI

```bash
pip install -e ".[ui]"
make ui
```

### Command reference

| Command | Purpose |
|---|---|
| `make install` | Install the package with dev tools |
| `make ingest` | Build the vector store from the corpus |
| `make query Q="..."` | Ask one question from the command line |
| `make eval` | Run the RAGAS evaluation (override `MODEL` and `JUDGE`) |
| `make ui` | Launch the Streamlit chat UI |
| `make test` | Run the pytest suite |
| `make lint` / `make format` | Run ruff, or black, over `src` and `tests` |

## Configuration

All behavior is driven by [`configs/config.yaml`](configs/config.yaml). The main groups are:

| Section | Key settings |
|---|---|
| `chunking` | `strategy: clause`, `max_chunk_words: 220` |
| `embedding` | `BAAI/bge-small-en-v1.5`, 384 dimensions |
| `vector_store` | Chroma, `data/chroma`, collection `brokerage_corpus` |
| `retrieval` | `top_k: 5`, BM25 and semantic top-K of 20, `rrf_k: 60`, reranker model, `min_rerank_score: -3.0` (abstention gate) |
| `query_transform` | Model, timeout, retries, backoff |
| `generation` | Model, timeout, retries, backoff |

The `min_rerank_score` threshold is a conservative starting point and has not been tuned empirically. Revisiting it against the evaluation results is a sensible next step.

## Testing

```bash
make test
```

The pytest suite lives in `tests/` and mirrors the `src/` layout, covering chunking, configuration, fusion, ingestion, generation, query transformation, retrieval, and schemas. Acceptance criteria in [`specs/acceptance-criteria.md`](specs/acceptance-criteria.md) are traced to the test suite (AC-01 to AC-07), the golden set (AC-02, AC-05 to AC-08), and the evaluation harness and committed reports (AC-08 to AC-10).

## Guardrails & Responsible Use

The assistant's behavior is bound by a documented policy ([`docs/guardrail-policy.md`](docs/guardrail-policy.md)):

- **Citation-required.** Every answer carries at least one clause-level citation.
- **Abstention-preferred.** When the context does not support a confident answer, the assistant says so and does not fill gaps with invented detail. A partial answer is scoped to what the context supports, and the unsupported part is flagged.
- **Information-only.** The assistant states what the policy says ("the policy states X"). It does not give definitive legal or financial advice, approve trades, or make decisions on anyone's behalf.
- **Out-of-scope handling.** Questions about real accounts or trades, or anything outside the five corpus categories, are declined.

This project is a research and engineering demonstration. Its output is not a substitute for licensed legal, financial, or compliance advice.

## Known Limitations

Being explicit about limits is part of the design. The evaluation surfaced these, and they are documented rather than hidden.

- **Vocabulary-gap retrieval miss (Q04).** For the ambiguous question "What are the limits on my trading activity?", two relevant clauses (`RB-03.1`, "price band", and `MFO-05.2`, "may not exceed") were never retrieved, because their wording does not contain the word "limit". Both lexical and semantic search missed them. Query expansion or a synonym-aware retriever would be the natural next step.
- **Partial retrieval miss (Q13).** A three-clause multi-part question missed one of its three clauses (`SET-06.2`), and the answer correctly omitted that detail instead of inventing it.
- **Synthetic corpus.** The policies are fictional and written for this project. They illustrate the approach but are not a real rulebook, so results should not be read as performance on live regulatory text.
- **Small evaluation set.** Twenty answerable questions give a useful but limited signal. Judge scores on multi-fact questions showed run-to-run instability.
- **Untuned abstention threshold.** `min_rerank_score` is set conservatively and has not been calibrated.
- **External dependency.** Query transformation and generation call the Gemini API. If it is unavailable, the system falls back or abstains, but answer quality depends on that service.
- **Latency.** Two LLM calls per question give a typical response time of 2–10 seconds.

## Documentation Index

| Document | What it covers |
|---|---|
| [`docs/business-case.md`](docs/business-case.md) | Problem, target users, corpus description, guardrails, success metrics |
| [`docs/guardrail-policy.md`](docs/guardrail-policy.md) | Citation, abstention, information-only, and out-of-scope policy |
| [`docs/embedding-selection.md`](docs/embedding-selection.md) | Why `bge-small-en-v1.5`, compared with three alternatives |
| [`docs/model-comparison.md`](docs/model-comparison.md) | Two-model comparison and generation-model selection (AC-10) |
| [`docs/cost-latency-notes.md`](docs/cost-latency-notes.md) | Latency and cost estimate for a representative query |
| [`docs/screenshots/snippets.md`](docs/screenshots/snippets.md) | UI screenshots with the question asked and why each matters |
| [`specs/acceptance-criteria.md`](specs/acceptance-criteria.md) | AC-01 to AC-10 as testable Given/When/Then criteria |
| [`eval/reports/failure_taxonomy.md`](eval/reports/failure_taxonomy.md) | Retrieval, grounding, and synthesis failure analysis |
| [`eval/reports/run1_gemini-3.5-flash-lite.md`](eval/reports/run1_gemini-3.5-flash-lite.md) | Evaluation run 1 |
| [`eval/reports/run2_gemini-3.1-flash-lite.md`](eval/reports/run2_gemini-3.1-flash-lite.md) | Evaluation run 2 |

## License

Released under the [MIT License](LICENSE).

The corpus under `corpus/` is synthetic and was written for this project. It contains no real client, account, trade, or organizational data.
