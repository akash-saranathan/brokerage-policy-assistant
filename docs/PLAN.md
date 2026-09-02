# Brokerage Rules & Trading Policy Assistant — End-to-End Build Plan

> Temporary reference copy of the approved build plan. Remove this file once the project is complete — it is a working reference, not part of the graded submission. `docs/ref-doc.md` (the assignment brief/problem statement PDF, originally saved as `business-case.md` and since renamed) remains untouched and is reference-only — **excluded from graded evidence**. `docs/business-case.md` is a **fresh document** authored in Phase 1 describing this project's own solution — it is not a copy of the brief.

## Context

This is a graded capstone (assignment brief: `docs/ref-doc.md`, ID AAIE_007_CAP) scored automatically against a 100-mark rubric — 21 parameters across 6 categories, only *committed repo evidence* counts. The repo (`d:\RAG PROJ`) currently holds `docs/ref-doc.md` (reference-only brief), `docs/PLAN.md` (this working plan), and `pyproject.toml`. The goal of this plan is to make sure **every** AC (AC-01–10), **every** NFR (NFR-01–08), **every** rubric line-item (Sections 7.1–7.6), and the 8.1 Mandatory checklist has a concrete, committed artifact behind it — nothing satisfied "implicitly." The user will direct execution one phase (or sub-step) at a time; no code is written until they say to proceed with a specific step.

Two prior gaps identified and now folded into the plan below: (1) `specs/` with testable AC-NN criteria and a guardrail *policy* doc were missing explicit ownership — now pinned to Phase 1. (2) The AC-10 two-model comparison is **Gemini Flash vs Gemini Flash-Lite** (user decision — free-tier friendly, avoids Pro's stricter rate limits derailing Phase 4 within the 15-hour budget).

## Ground Rules Carried Through Every Phase

- Stack is fixed: Python 3.11+, LangChain/LCEL, Google Gemini (Flash + Flash-Lite) as sole LLM provider, local Sentence-Transformers embeddings, Chroma (persisted, no Docker), `rank_bm25` + RRF fusion, CrossEncoder reranker, RAGAS (Gemini judge). No external DB service.
- Synthetic data only, everywhere — corpus, PII in logs, eval set.
- Every requirement ID (AC-NN, NFR-NN) referenced explicitly in code docstrings/comments **and** in `docs/`/`specs/` — traceability must be visible, not inferred.
- Config-driven, not hard-coded: chunk size/overlap, top-K, thresholds, reranker settings, model names all in a committed config file, never inline.
- **Git workflow (local-only, no remote configured yet — GitLab remote is only reachable from the office laptop):**
  - `phase-1-foundation` branches off `main`. Every subsequent phase branch branches off the **previous phase's branch**, not off `main`: `phase-2-retrieval` ← `phase-1-foundation` ← ... ← `phase-5-hygiene` ← `phase-4-evaluation`. This keeps every branch fully runnable on its own (it carries all prior phases' work plus its own).
  - Commit incrementally and honestly as work actually progresses within a phase (e.g. "add corpus docs", "implement chunking pipeline", "add ingestion tests") — never one giant end-of-phase commit.
  - **Never run `git merge` locally, on any branch, at any point.** All merging happens later via Merge Request on GitLab once the remote is added, strictly in phase order (Phase 1 MR merged before Phase 2 MR opens, and so on), using the **"Merge commit"** strategy. The "≥3 `--no-ff` merges" requirement is satisfied by that eventual MR sequence, not by anything done locally now.
  - Never push anywhere — no remote is configured.
  - Confirm which branch is currently checked out before starting each phase's work.
- Only committed artifacts count: sample outputs, a refusal/abstention example, eval reports, and the golden set must all be committed files, not just terminal output.

## Repo Structure (target, built incrementally — professional src-layout Python package)

```
.
├── .env.example                        [Phase 1]
├── .gitignore                          [Phase 1]
├── LICENSE                             [Phase 1]  (MIT, standard for a portfolio-visible capstone)
├── pyproject.toml                      [Phase 1]  (deps, metadata, ruff/black/pytest config — single source of truth, no requirements.txt duplication)
├── README.md                           [Phase 5, stubbed Phase 1]  single-command quick-start
├── Makefile                            [Phase 1]  thin wrappers: `make ingest` / `make eval` / `make run` — the "single documented command" NFR-02 points to
├── docs/
│   ├── ref-doc.md                      (exists — assignment brief/problem statement, reference only, excluded from graded evidence, untouched)
│   ├── business-case.md                [Phase 1]  fresh doc authored about THIS solution — problem, target users, corpus description, guardrails, success metrics (NOT the assignment brief)
│   ├── guardrail-policy.md             [Phase 1]
│   ├── embedding-selection.md          [Phase 1]
│   ├── model-comparison.md             [Phase 4]
│   ├── cost-latency-notes.md           [Phase 5]
│   └── PLAN.md                         (this file — temporary, removed before final submission)
├── specs/
│   └── acceptance-criteria.md          (AC-01..AC-10 in testable form)  [Phase 1]
├── configs/
│   └── config.yaml                     [Phase 1/2]  chunking, top-K, RRF weights, thresholds, reranker + model names — all externalized here, nothing hard-coded
├── corpus/                             synthetic source docs (30-40, clause-numbered, 150-400 words each), grouped by doc type  [Phase 1]
│   ├── rulebook/
│   ├── margin_fo_policy/
│   ├── settlement_procedures/         (settlement AND payout)
│   ├── account_terms/                 (account-opening AND trading terms)
│   └── fees_schedule/
├── src/
│   └── brokerage_assistant/            installable package (src-layout keeps tests honest — they import the built package, not loose scripts)
│       ├── __init__.py
│       ├── cli.py                      single entry point: ingest / query / eval subcommands
│       ├── ingestion/                  chunking, embedding, indexing        [Phase 1]
│       ├── retrieval/                  BM25, semantic, RRF fusion, reranker, query transform  [Phase 2]
│       ├── generation/                 structured output schema, citation extraction, abstention, guardrail prompt  [Phase 3]
│       ├── config/                     typed config loader for configs/config.yaml  [Phase 1/2]
│       └── schemas/                    shared Pydantic models (answer object, citation, etc.)  [Phase 3]
├── tests/                              pytest, mirrors src/ layout, each test module tags the AC-NN/NFR-NN it covers
│   ├── test_ingestion.py               [Phase 1]  — must actually run ingestion twice and assert vector count is unchanged on the 2nd run (proves AC-01 idempotency, not just claims it)
│   ├── test_retrieval.py               [Phase 2]
│   ├── test_generation.py              [Phase 3]
│   └── test_config.py                  [Phase 1]
├── eval/
│   ├── golden_set.json                 (>=20 Q&A, AC-NN tagged)  [Phase 4]
│   ├── run_eval.py                     RAGAS scoring, re-runnable          [Phase 4]
│   ├── reports/                        committed metric outputs, failure taxonomy  [Phase 4]
│   └── samples/                        committed sample answers incl. 1 refusal example  [Phase 3/4]
└── app/
    └── streamlit_app.py                optional UI with citation highlighting  [Phase 5, stretch]
```

**Why this shape (professional-repo notes):**
- **src-layout** (`src/brokerage_assistant/`) instead of loose top-level scripts — prevents accidental imports of uninstalled code, standard for any repo meant to look production-grade.
- **`pyproject.toml`** as the single dependency/metadata source (not a bare `requirements.txt`) — pinned versions, plus `[tool.ruff]`/`[tool.black]`/`[tool.pytest]` config in one place. Directly feeds Rubric 7.6 "engineering hygiene."
- **`tests/` mirrors `src/`** and every test module references the AC-NN/NFR-NN it exercises in its docstring — this is what the AC-Traceability Rule and NFR-referencing actually point to, not just `specs/` prose.
- **`configs/config.yaml`** is the one place chunk size, top-K, RRF weights, thresholds, reranker settings, and model names live — satisfies NFR-04 by construction rather than by discipline.
- **`Makefile`** gives the single documented command NFR-02 and the README quick-start need, without hiding multi-step setup in prose.
- **`.gitignore`**, `.env.example`, no `requirements.txt`/`Pipfile` duplication, MIT `LICENSE` — standard hygiene for a repo that will be read by a reviewer/grader, not just run once.

## Phase-by-Phase Plan

### Phase 1 — Foundation, Spec Scaffolding & Corpus
Satisfies: AC-01, NFR-01, NFR-03, NFR-04 (partial), Rubric 7.1 (all 15 marks), Rubric 7.2 (all 15 marks).

1. Repo scaffold: full folder tree above, `pyproject.toml` (pinned deps + ruff/black/pytest config), `Makefile`, `.env.example`, `.gitignore`, `LICENSE` (MIT), initial `README.md` stub, `src/brokerage_assistant/` package skeleton with `__init__.py` files, empty `tests/` scaffold.
2. `docs/business-case.md` — a **fresh document authored about this project's own solution**: problem statement, target users, corpus description, domain guardrails, success metrics. This is *not* a copy of `docs/ref-doc.md` (the assignment brief, kept separately, reference-only, excluded from graded evidence) — it documents what this repo actually builds and why.
3. `specs/acceptance-criteria.md` — AC-01 through AC-10 written in testable form (Given/When/Then or similar), each tagged with its AC-NN id — this is what later tests/eval entries will reference.
4. `docs/guardrail-policy.md` — documented policy: citation-required, abstention behavior, information-only/no-advice stance, out-of-scope handling. (Distinct from the runtime guardrail *prompt*, which comes in Phase 3.)
5. Synthetic corpus: 30-40 clause-numbered documents covering rulebook analogue, margin/F&O policy, settlement & payout procedures, account/trading terms, fees & brokerage schedule. No real/confidential data.
   - **Size constraints (token efficiency, no padding):** 150–400 words per document, 4–8 numbered clauses per document.
   - **Category balance:** 6–8 documents per category (5 categories × 6–8 = 30–40 total) — not, e.g., 26 in one bucket + 1 each elsewhere — so Phase 4's golden eval set can draw real questions against every category, not just the largest.
   - **Category scope clarification:** `settlement_procedures/` must cover **both** settlement **and** payout procedures (not settlement alone); `account_terms/` must cover **both** account-opening **and** trading terms (not one or the other).
6. Chunking strategy implemented and justified (not naive fixed-size only) — rationale documented alongside the ingestion code.
7. Embedding model chosen (BGE/E5/MiniLM) + `docs/embedding-selection.md` (MTEB-informed rationale, dimensionality/cost trade-offs).
8. Ingestion pipeline: chunk → embed → persist into Chroma, with metadata (source doc, section/clause id, doc type). Must be re-runnable and idempotent (re-running doesn't duplicate vectors).
9. Retrieval/chunk params externalized into a config file from the start (chunk size, overlap) — NFR-04 begins here.
10. All work committed incrementally on `phase-1-foundation` (branched off `main`). No local merge — stays open until a later GitLab MR.

### Phase 2 — Retrieval Engine
Satisfies: AC-03, AC-04, AC-07, NFR-04 (complete), Rubric 7.3 (all 25 marks).

1. BM25 lexical retriever (`rank_bm25`) over the same corpus.
2. Semantic retriever over the Chroma index.
3. Fusion via Reciprocal Rank Fusion combining both result sets.
4. Cross-encoder reranking stage (Sentence-Transformers CrossEncoder) selecting final top-K from fused candidates.
5. Query transformation (rewrite/expansion/decomposition) for multi-part or ambiguous queries, applied before retrieval.
6. All retrieval knobs (top-K, RRF weights, similarity thresholds, reranker model/settings) in the externalized config — none hard-coded.
7. All work committed incrementally on `phase-2-retrieval` (branched off `phase-1-foundation`). No local merge.

### Phase 3 — Grounded Generation
Satisfies: AC-02, AC-05, AC-06, NFR-08, Rubric 7.4 (all 15 marks).

1. Structured output schema (Pydantic/JSON schema): answer text, ≥1 clause-level citation (doc + section/clause id), applicable rule/policy clause, any threshold/timeline, required action, confidence/grounding indicator.
2. Grounding/guardrail prompt (runtime counterpart to Phase 1's policy doc) enforcing citation-required, abstention-preferred behavior.
3. Abstention logic: when retrieved context doesn't support an answer, return an explicit abstain/low-confidence response instead of fabricating.
4. Basic query/answer logging (NFR-08) — no answer returned without provenance above the abstention threshold; synthetic PII never logged in plaintext (ties back to NFR-03).
5. Commit sample outputs to `eval/samples/` demonstrating: (a) a normal grounded answer with citations, (b) one explicit abstention/refusal example — both required as committed evidence, not just console output.
6. All work committed incrementally on `phase-3-generation` (branched off `phase-2-retrieval`). No local merge.

### Phase 4 — Evaluation Harness
Satisfies: AC-08, AC-09, AC-10, NFR-05, NFR-06, NFR-07 (metric groundwork), Rubric 7.5 (all 20 marks), Rubric 7.6 (partial — comparison + reproducibility).

1. `eval/golden_set.json`: ≥20 questions with reference answers/expected contexts, each entry tagged with the AC-NN id(s) it exercises (AC-Traceability Rule).
2. `eval/run_eval.py`: re-runnable, deterministic script computing RAGAS metrics — context precision, context recall, faithfulness, answer relevancy — against the golden set. Results committed to `eval/reports/`.
3. Gemini API calls (judge calls + generation calls) wrapped with basic retry/backoff and graceful fallback on repeated failure (NFR-05) — important given free-tier rate limits on 20+ questions × 4 metrics × 2 models. **This phase is 150–250+ Gemini calls** (2 systems × 20+ questions × 4 RAGAS metrics × judge calls) — batch/pace requests deliberately rather than firing all at once, to avoid burning a day's free-tier quota mid-eval and stalling on a Pacific-time reset.
4. Failure-taxonomy analysis: categorize failures as retrieval vs grounding vs synthesis, committed as part of the eval report.
5. Two-model comparison: run the same golden set through Gemini Flash and Gemini Flash-Lite as the systems under test, commit metrics + a written selection rationale to `docs/model-comparison.md`. **RAGAS judge model must stay fixed (Gemini Flash) across both runs** — only the system-under-test changes, otherwise Flash vs Flash-Lite stops being an apples-to-apples comparison.
6. All work committed incrementally on `phase-4-evaluation` (branched off `phase-3-generation`). No local merge.

### Phase 5 — Interface, Hygiene & Wrap-up
Satisfies: NFR-02, remaining Rubric 7.6 marks, 8.1 Mandatory checklist closure.

> **Note:** a lightweight Streamlit chat UI (`app/streamlit_app.py`, `make ui`) was built early, right after Phase 3 and ahead of the `GOOGLE_API_KEY` being added for Phase 4 — pulled forward purely as a manual-testing aid to eyeball grounding/citations while developing, not as this phase's formal interface deliverable. It's a thin layer over `RetrievalPipeline`/`generate_answer()`, no logic duplicated. Formal Phase 5 polish below (README, cost/latency notes, final hygiene, and any further UI work such as citation highlighting) still happens in its normal place, on schedule.

1. `README.md`: single documented command to run ingestion + retrieval + eval end-to-end, using committed sample data (NFR-02).
2. `docs/cost-latency-notes.md`: brief concept-level note on approximate cost/latency for a representative query (NFR-07) — no benchmarking required, just a documented estimate.
3. Final secrets/config audit: confirm nothing sensitive committed, `.env.example` complete and accurate.
4. Optional/stretch (Good-to-Have, not required for Pass/Merit floor): Streamlit UI with citation highlighting over the existing pipeline — only after all Mandatory items are committed and verified. (The manual-testing version above already exists; this step is about polishing it into the graded deliverable, e.g. citation highlighting.)
5. Final traceability pass: grep every AC-NN/NFR-NN id across `specs/`, `docs/`, code docstrings, and `eval/golden_set.json` to confirm each has at least one concrete reference (AC-Traceability Rule) — fix any orphaned ID before calling this done. **Also delete `docs/PLAN.md`** at this point — it's a working reference, not graded evidence, and this is the explicit checklist item so it isn't forgotten in the last-mile rush.
6. All work committed incrementally on `phase-5-hygiene` (branched off `phase-4-evaluation`). No local merge — the entire phase-1→5 chain waits for the office-laptop GitLab MR sequence (Phase 1 MR merged before Phase 2 MR opens, and so on).

## Full Requirement Coverage Map

| Source | Where it's satisfied |
|---|---|
| AC-01 (ingest 30-40 docs, idempotent) | Phase 1 |
| AC-02 (grounded answer + citation) | Phase 3 |
| AC-03 (hybrid + fusion) | Phase 2 |
| AC-04 (reranking) | Phase 2 |
| AC-05 (abstention) | Phase 3 |
| AC-06 (structured output) | Phase 3 |
| AC-07 (query transformation) | Phase 2 |
| AC-08 (golden set ≥20) | Phase 4 |
| AC-09 (RAGAS metrics committed) | Phase 4 |
| AC-10 (2-LLM comparison) | Phase 4 (Flash vs Flash-Lite) |
| NFR-01 (no secrets) | Phase 1, audited again Phase 5 |
| NFR-02 (single-command reproducible) | Phase 5 |
| NFR-03 (synthetic/no plaintext PII in logs) | Phase 1 (data), Phase 3 (logging) |
| NFR-04 (externalized config) | Phase 1 start, complete Phase 2 |
| NFR-05 (retries/graceful fallback) | Phase 4 (also applies to Phase 3 generation calls) |
| NFR-06 (reproducible quality claims) | Phase 4 |
| NFR-07 (cost/latency note) | Phase 5 |
| NFR-08 (logging + no answer w/o provenance) | Phase 3 |
| Rubric 7.1 Business & Requirements (15) | Phase 1 (business-case.md authored fresh; specs/ + guardrail policy added) |
| Rubric 7.2 Ingestion & Indexing (15) | Phase 1 |
| Rubric 7.3 Retrieval Quality (25) | Phase 2 |
| Rubric 7.4 Generation & Grounding (15) | Phase 3 |
| Rubric 7.5 RAG Evaluation (20) | Phase 4 |
| Rubric 7.6 Model Selection & Engineering (10) | Phase 4 (comparison) + Phase 5 (hygiene, cost/latency) |
| 8.1 Mandatory deliverables checklist | Closed out across Phases 1–5, verified in Phase 5 step 5 |
| Git: ≥3 `--no-ff` PR merges | Deferred: satisfied later via 5 sequential GitLab MRs (Phase 1→5, in order) once the office remote is added — no local merges |

## Verification (end of each phase, and again at the end)

- Re-run the single documented command from a clean checkout — pipeline and eval must both succeed with only committed sample data.
- Confirm no uncommitted files are load-bearing (`git status` clean against what's claimed as evidence).
- Grep the codebase/docs for every AC-NN and NFR-NN id to confirm at least one reference each (traceability check, formalized in Phase 5 but worth spot-checking after each phase too).
- Manually inspect one committed grounded answer and one committed abstention example for correctness of citations/structure.

## How We'll Proceed

This plan is the full roadmap; no phase starts until the user says so. Work proceeds one phase (or specific sub-step) at a time — implement just that slice, then stop for review before continuing.
