# Implementation Learning Log

This file is for understanding only — it explains, in plain language, what was built in each phase, why it was built that way, and how it actually works. It is not graded evidence and is not referenced by the rubric; `docs/business-case.md`, `specs/acceptance-criteria.md`, and the code itself are the graded artifacts. Think of this as the notes you'd want if you came back to this project in six months and needed to remember why it looks the way it does.

A new `## Phase N` section is appended here after each phase — nothing above is rewritten.

---

## Phase 1 — Foundation, Spec Scaffolding & Corpus

### 1. What was built

**Project scaffold** (not domain logic, just the skeleton every Python project needs):
- `pyproject.toml` — declares the project's dependencies and tool settings (ruff, black, pytest) in one file.
- `Makefile` — short aliases like `make ingest` so you don't have to remember the full Python command.
- `.gitignore`, `.env.example`, `LICENSE`, `README.md` — standard repo hygiene.
- `src/brokerage_assistant/` — the actual Python package, with empty sub-folders (`ingestion/`, `retrieval/`, `generation/`, `config/`, `schemas/`) that later phases fill in.
- `tests/` — where all automated tests live.

**Documentation deliverables:**
- `docs/business-case.md` — a fresh write-up (not a copy of the assignment brief) describing the problem, who uses this, what the corpus contains, the guardrails, and how success is measured.
- `specs/acceptance-criteria.md` — takes the 10 acceptance criteria (AC-01 to AC-10) from the assignment brief and rewrites each as a concrete "Given / When / Then" test scenario, so it's obvious later exactly what would make each one pass or fail.
- `docs/guardrail-policy.md` — a plain policy statement (not code) describing four rules the assistant must follow: always cite a source, prefer saying "I don't know" over guessing, never give definitive advice, and decline anything outside its five topic areas.
- `docs/embedding-selection.md` — explains which embedding model was picked and why, compared against three alternatives.

**The corpus** — `corpus/` — 35 small synthetic documents (not real brokerage data), split into five folders of 7 documents each:
- `rulebook/` (order types, trading hours, circuit breakers...)
- `margin_fo_policy/` (margin requirements, leverage limits...)
- `settlement_procedures/` (when trades settle, when money and shares move)
- `account_terms/` (KYC, account opening, trading terms)
- `fees_schedule/` (brokerage rates, taxes, charges)

Each document is a Markdown file with a small metadata header and 4-8 numbered "clauses" (e.g. `MFO-01.1`, `MFO-01.2`).

**The ingestion pipeline** — the code that turns those 35 files into something searchable:
- `src/brokerage_assistant/ingestion/parser.py` — reads a corpus file and extracts its clauses.
- `src/brokerage_assistant/ingestion/chunking.py` — decides how to split text into pieces for embedding (the "chunking strategy").
- `src/brokerage_assistant/ingestion/embeddings.py` — turns text into vectors (lists of numbers) using a local AI model.
- `src/brokerage_assistant/ingestion/vectorstore.py` — saves those vectors to disk in a searchable database (Chroma).
- `src/brokerage_assistant/ingestion/ingest.py` — the orchestrator that runs all four of the above in order.
- `src/brokerage_assistant/config/loader.py` + `configs/config.yaml` — all the tunable settings (chunk size limits, model names, folder paths) live in one YAML file instead of being buried in code.
- `src/brokerage_assistant/cli.py` — lets you run `python -m brokerage_assistant.cli ingest` from the terminal.
- `tests/test_chunking.py`, `tests/test_config.py`, `tests/test_ingestion.py` — automated tests, including one that proves re-running ingestion doesn't create duplicate data.

### 2. Why each piece exists

**Why a fresh `business-case.md` instead of reusing the assignment brief?** The brief (`docs/ref-doc.md`) describes what any student's submission should cover in general. `business-case.md` describes what *this specific repo* actually does — its own corpus, its own guardrail wording, its own success metrics. Keeping them separate means the graded doc reflects the real build, not a copy-paste of the instructions.

**Why a separate `guardrail-policy.md` from the prompt that will eventually go into the AI model (built in Phase 3)?** A policy document is something a human (or a grader) can read and audit without needing to run any code. The prompt is how that policy gets *enforced* at runtime. Keeping them as two separate things means you can check "does the written policy make sense?" independently of "does the code actually implement it correctly?"

**Why clause-based chunking instead of fixed-size chunking (e.g. "split every 200 characters")?** Fixed-size chunking is simpler to write, but it doesn't know where one rule ends and another begins — it might cut a sentence in half, or glue the end of one rule to the start of an unrelated one. Since every citation in this system has to point at one specific clause (like "MFO-01.2"), and every clause here was already written as a complete, self-contained rule, the natural chunk boundary is the clause itself. This means: (a) a chunk is never a half-sentence, (b) a chunk is never two unrelated rules mashed together, and (c) "the chunk that was retrieved" and "the citation shown to the user" are literally the same piece of text — no separate bookkeeping needed to map one to the other. See the long comment at the top of `chunking.py` for the full reasoning, including what happens if a clause is ever too long (a documented fallback splits it further, even though no current corpus document is long enough to trigger it).

**Why `BAAI/bge-small-en-v1.5` for embeddings, and why local instead of an API?** The project rules require a local, open-source embedding model (not a paid API) — see `docs/embedding-selection.md` for the full comparison table. In short: a smaller/faster model (MiniLM) had noticeably worse retrieval quality; a bigger model (bge-base) had only a small quality edge for 3x the size. bge-small sits at the sweet spot for a small, 35-document corpus where the main challenge is telling apart closely related clauses (e.g. "initial margin" vs "exposure margin"), not handling huge documents.

**Why Chroma for the vector store?** It's specified in the fixed tech stack (no Docker, no external database service allowed), and it can persist data to a plain folder on disk — no server process to manage, which fits the "pip + Python only" constraint.

**Why upsert instead of insert for saving vectors?** "Insert" would fail or create duplicates if you ran ingestion twice. "Upsert" (update-or-insert) means: if a chunk with this exact ID already exists, overwrite it in place; if not, add it. Since every chunk's ID is built from its document and clause number (e.g. `MFO-01:MFO-01.2`), running ingestion again on unchanged files always produces the exact same IDs, so nothing gets duplicated. This is what makes AC-01's "idempotent" requirement true, not just claimed.

**Why one YAML config file instead of constants scattered in the code?** So that changing something like the embedding model name, or a future chunk-size limit, never requires touching Python code — just the config file. This is also literally what NFR-04 (the requirement that says "don't hard-code retrieval parameters") is asking for.

### 3. How it actually works, step by step

Running `make ingest` (or `python -m brokerage_assistant.cli ingest`) does this:

1. **Load config** (`config/loader.py`) — reads `configs/config.yaml` and validates it against a typed schema (Pydantic), so a typo in the YAML fails loudly instead of silently doing the wrong thing.
2. **Parse the corpus** (`ingestion/parser.py`) — for every `.md` file under `corpus/`, it reads the YAML front-matter at the top (`doc_id`, `doc_type`, `title`), then scans the rest of the file for lines starting with `## Clause <ID>`, and treats everything between one clause heading and the next as that clause's text. The result is a flat list of `Clause` objects, one per numbered clause across all 35 documents.
3. **Chunk the clauses** (`ingestion/chunking.py`) — for each clause, if it's under 220 words it becomes exactly one chunk; if (hypothetically) it were longer, it gets split on sentence boundaries into multiple chunks so no single chunk exceeds that limit. Every chunk gets a stable ID like `MFO-01:MFO-01.2`.
4. **Embed the chunks** (`ingestion/embeddings.py`) — every chunk's text is fed through the local `bge-small-en-v1.5` model, which outputs a 384-number vector representing that text's meaning. This runs entirely on your machine, no API call, no internet needed after the model is first downloaded.
5. **Persist to Chroma** (`ingestion/vectorstore.py`) — all chunks, their vectors, their text, and their metadata (doc id, doc type, clause id, clause title, source file path) get upserted into a Chroma collection stored under `data/chroma/` on disk.
6. **Report the count** — the pipeline returns how many vectors are now in the store, which the CLI prints.

Running it a second time repeats steps 1-5 exactly, but since every chunk ID is the same as before, step 5 overwrites the existing entries instead of adding new ones — so the total vector count stays the same. That's the behavior `tests/test_ingestion.py::test_ingestion_is_idempotent` checks directly: it calls `run_ingestion()` twice against the same (temporary, test-only) store and asserts the count didn't change.

### 4. AC / NFR / rubric coverage — pointing at the actual code

| Requirement | Where it's actually satisfied |
|---|---|
| **AC-01** (ingest ≥30 docs, idempotent, re-runnable, with metadata) | `ingestion/ingest.py::run_ingestion()` orchestrates the whole pipeline; `ingestion/vectorstore.py::VectorStore.upsert_chunks()` is what makes it idempotent (upsert by stable `chunk_id`, not insert); metadata fields are set in the same method. Proven, not just claimed, by `tests/test_ingestion.py::test_ingestion_is_idempotent`. |
| **NFR-01** (no secrets committed) | `.env.example` holds placeholder values only; `.gitignore` excludes `.env`. Nothing in Phase 1's code reads a Gemini key at all — ingestion is 100% local. |
| **NFR-03** (synthetic data only) | Every file under `corpus/` — all 35 documents describe a fictional "Meridian Exchange" / "Northbridge Securities", not any real organization. |
| **NFR-04** (externalized config, not hard-coded) | `configs/config.yaml` holds chunk limits, the embedding model name, and vector store paths; `config/loader.py` is the only code that reads it, and every other module receives these values as parameters rather than hard-coding them. |
| **Rubric 7.1 — Business & Requirements (15 marks)** | `docs/business-case.md` (clarity), `specs/acceptance-criteria.md` (testable AC form), `docs/guardrail-policy.md` (documented guardrails). |
| **Rubric 7.2 — Ingestion & Indexing (15 marks)** | Chunking strategy + rationale: `ingestion/chunking.py` module docstring. Embedding selection rationale: `docs/embedding-selection.md`. Populated, persisted vector store with metadata: `ingestion/vectorstore.py`. |

### 5. Design trade-offs, in plain terms

- **Clause-based chunking over fixed-size chunking**: simpler to reason about and citation-friendly, at the cost of relying on the corpus already being well-segmented into clauses. This only works because the corpus was *authored* with that structure in mind from the start — it wouldn't work as-is on a messy, unstructured PDF.
- **bge-small over bge-base**: bge-base scores a couple of points higher on the standard MTEB retrieval benchmark, but it's 3x bigger and produces vectors twice as large (768 vs 384 numbers) for a corpus of just 35 documents where that quality gap likely won't even be measurable. Chose the cheaper option since the corpus size doesn't demand the bigger model.
- **Upsert-by-ID over "wipe and rebuild every time"**: an alternative idempotency strategy would be to delete the whole collection and rebuild it from scratch on every run. That would also be idempotent, but upsert-by-ID is cheaper (skips re-writing unchanged chunks) and is closer to how a real incremental ingestion pipeline would behave if the corpus grew over time.
- **A single `config.yaml` for both Phase 1 and Phase 2 settings**: retrieval settings (top-K, reranker model) that Phase 2 will actually use are already present in the config file, even though nothing reads them yet. This was a deliberate choice to have one externalization point from the very start, rather than adding a second config file later.
