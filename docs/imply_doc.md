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

**Why a fresh `business-case.md` instead of reusing the assignment brief?** The assignment brief (not included in this repository) describes what any student's submission should cover in general. `business-case.md` describes what *this specific repo* actually does — its own corpus, its own guardrail wording, its own success metrics. Keeping them separate means the graded doc reflects the real build, not a copy-paste of the instructions.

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

---

## Phase 2 — Retrieval Engine

### 1. What was built

- `src/brokerage_assistant/retrieval/bm25_retriever.py` — keyword-based (lexical) search over the corpus.
- `src/brokerage_assistant/retrieval/semantic_retriever.py` — meaning-based (vector) search over the Chroma store built in Phase 1.
- `src/brokerage_assistant/ingestion/vectorstore.py` — gained one new method, `query()`, so the semantic retriever can ask Chroma for nearest neighbors (Phase 1 only ever wrote to this store; Phase 2 is the first code that reads from it).
- `src/brokerage_assistant/retrieval/fusion.py` — Reciprocal Rank Fusion (RRF), which merges the BM25 list and the semantic list into one combined ranking.
- `src/brokerage_assistant/retrieval/reranker.py` — a cross-encoder model that re-scores the fused candidates more carefully before the final list is produced.
- `src/brokerage_assistant/retrieval/query_transform.py` — rewrites a user's question before it's searched, using one Gemini call to genuinely handle rewriting/expansion/decomposition (including real ambiguity), with a local rule-based fallback (conjunction-splitting + acronym expansion) if that call fails.
- `src/brokerage_assistant/llm/gemini_client.py` — a small shared wrapper around the Gemini chat model (via LangChain), so every place in the project that calls Gemini goes through one client construction path.
- `src/brokerage_assistant/llm/retry.py` — a shared retry/backoff helper (NFR-05): retries a failing Gemini call a configured number of times before giving up, so callers can catch one failure type and decide how to degrade gracefully.
- `src/brokerage_assistant/retrieval/pipeline.py` — the orchestrator, `RetrievalPipeline`, that runs all of the above in order for a single incoming question.
- `tests/test_fusion.py`, `tests/test_query_transform.py`, `tests/test_retrieval.py` — automated tests, the last of which ingests the real corpus and runs a full question through the entire pipeline.

> **Correction note:** an earlier version of this section justified query transformation as deliberately local-only, citing a "no Gemini outside generation/eval" project rule. That rule doesn't actually exist in the project requirements — it was an incorrect assumption. Query transformation was upgraded to call Gemini for real, with the local logic kept only as a fallback. The corrected reasoning is below.

### 2. Why each piece exists

**Why both BM25 and semantic search, instead of just one?** They fail in different, complementary ways. BM25 (lexical) is excellent when the question uses the exact same words as the corpus (e.g. "STT" matching "STT" verbatim) but misses a question that's phrased differently even though it means the same thing. Semantic search (vector similarity) is the opposite: it understands that "how much tax do I pay when I sell shares" is close in meaning to "Securities Transaction Tax," even with zero words in common, but it can occasionally miss an exact technical term buried in a sea of similar-sounding clauses. Running both and combining the results covers more ground than either alone — this is what AC-03 requires.

**Why Reciprocal Rank Fusion (RRF) specifically, instead of just averaging scores?** BM25 scores and vector-similarity scores are not measured on the same scale (one might range 0-30, the other -1 to 1) — averaging them directly would let whichever method happens to produce bigger numbers dominate, for no principled reason. RRF sidesteps this entirely by only looking at *rank position* (1st place, 2nd place, ...) in each list, never the raw score. A chunk that lands in the top few results of *both* lists gets a high combined score; a chunk that only one method liked still gets counted, just less.

**Why a cross-encoder reranker as a second stage, instead of just trusting the fused ranking?** BM25 and the embedding model both score a query against a chunk independently and fast, which is what makes them cheap enough to run over the whole corpus. A cross-encoder is slower but more accurate: it looks at the query and a candidate chunk *together* in one pass and produces a much better relevance judgment. Running it over every document in the corpus would be too slow, but running it only over the ~20-40 candidates that fusion already narrowed things down to is fast and meaningfully improves final quality. This two-stage "cheap broad search, then expensive narrow re-check" pattern is standard in retrieval systems for exactly this reason.

**Why a Gemini call for query transformation, and why keep a fallback at all?** AC-07 asks for genuine rewrite/expansion/decomposition, including *ambiguous* questions - not just ones with an obvious "and" to split on. A question like "What happens if I don't settle up in time?" has nothing to split and no acronym to expand, but a human (or an LLM) can tell it's plausibly asking about MTM shortfall penalties, short-delivery auction settlement, *or* withdrawal failures - three different corpus categories - and can rewrite it into several concrete, retrieval-ready questions covering those readings. A fixed rule-based splitter structurally cannot do this: it has no way to recognize ambiguity it wasn't explicitly programmed to look for. So Gemini is the primary path, called once per incoming query. The rule-based logic (conjunction-splitting + acronym expansion) is kept as a fallback specifically for NFR-05 ("provider calls implement basic retries and fail gracefully"): if the Gemini call fails or times out even after retries, retrieval still works - just with the simpler, less capable transformation - rather than the whole question failing outright.

### 3. How it actually works, step by step

Calling `RetrievalPipeline.build()` does two setup steps: it re-parses and re-chunks the corpus in memory (for BM25, which needs the full text of every chunk to build its index) and it opens a connection to the already-persisted Chroma store from Phase 1 (for semantic search - it does *not* re-ingest anything, just reads what's already there).

Then, for one incoming question, `pipeline.retrieve(query)` does:

1. **Query transformation** (`query_transform.py`) — the raw question is sent to Gemini with a prompt asking it to split multi-part questions, expand jargon/abbreviations, and - if the question is ambiguous enough to plausibly mean more than one thing - produce one rewritten query per plausible reading. Gemini's reply is expected to be a JSON array of strings, e.g. `["query one", "query two"]`, which gets parsed directly into the list of sub-queries retrieval will run. If that call fails (network issue, timeout, bad/unparseable response) after `max_retries` attempts with backoff, `transform_query()` falls back to the local rule-based path: splitting on "and"/"as well as"/a semicolon and expanding known acronyms from a fixed dictionary.
2. **Search, per sub-question** — each sub-question is run through both `BM25Retriever.search()` and `SemanticRetriever.search()` independently, each returning its own ranked list of chunk IDs.
3. **Fusion** (`fusion.py`) — all of those ranked lists (one BM25 list and one semantic list per sub-question) are merged into a single ranking using RRF.
4. **Reranking** (`reranker.py`) — the top fused candidates are re-scored by the cross-encoder model, using the *original, untransformed* question (the cross-encoder is accurate enough not to need the transformation step), and only the configured `top_k` survive.
5. **Return** — the final list of chunks (with full citation metadata already attached, since these are the same `Chunk` objects from Phase 1's chunking) is handed back to the caller. Phase 3 will be what turns this into an actual generated answer.

### 4. AC / NFR / rubric coverage — pointing at the actual code

| Requirement | Where it's actually satisfied |
|---|---|
| **AC-03** (hybrid retrieval + fusion) | `retrieval/bm25_retriever.py` + `retrieval/semantic_retriever.py` (the two retrieval methods), `retrieval/fusion.py::reciprocal_rank_fusion()` (the fusion), wired together in `retrieval/pipeline.py::RetrievalPipeline.retrieve()`. Proven by `tests/test_retrieval.py::test_hybrid_retrieval_surfaces_relevant_clause`. |
| **AC-04** (reranking before generation) | `retrieval/reranker.py::rerank()`, called as the last step of `pipeline.py::retrieve()`. Proven by `tests/test_retrieval.py::test_reranked_results_respect_configured_top_k`. |
| **AC-07** (query transformation for multi-part/ambiguous queries) | `retrieval/query_transform.py::transform_query()` - Gemini-based rewrite/expansion/decomposition via `transform_query_via_llm()`, applied before search in `pipeline.py::retrieve()`. Proven by `tests/test_query_transform.py::test_llm_path_handles_genuinely_ambiguous_single_clause_query` (real-Gemini, skipped without an API key) and `tests/test_retrieval.py::test_multi_part_query_surfaces_both_topics` (end-to-end). |
| **NFR-04** (externalized retrieval config) | Every tunable value used in `pipeline.py` (`top_k`, `bm25_top_k`, `semantic_top_k`, `rrf_k`, `reranker_model`) is read from `config.retrieval`; query-transform settings (`model_name`, `timeout_seconds`, `max_retries`, `backoff_seconds`) are read from `config.query_transform`. Both come from `configs/config.yaml` - none are hard-coded in the retrieval code. |
| **NFR-05** (retries and graceful fallback on repeated failure) | `llm/retry.py::call_with_retry()` wraps the Gemini call in `query_transform.py::transform_query()`; on exhausted retries it raises `GeminiCallFailed`, which `transform_query()` catches to fall back to `transform_query_fallback()` rather than crashing. Proven by `tests/test_query_transform.py::test_fallback_triggers_when_llm_path_is_unavailable` (forces the LLM path to fail via monkeypatch, no real API call needed). |
| **Rubric 7.3 — Retrieval Quality (25 marks)** | Hybrid search: bm25/semantic retrievers. RRF fusion: `fusion.py`. Reranking: `reranker.py`. Query transformation: `query_transform.py` (Gemini-based). Retrieval config surfaced: `configs/config.yaml`'s `retrieval:` and `query_transform:` sections. |

### 5. Design trade-offs, in plain terms

- **RRF over score-normalization approaches**: an alternative to RRF would be to normalize both score types (e.g. min-max scaling) and then average them. That can work, but it requires tuning and is sensitive to outlier scores skewing the normalization. RRF needs no tuning of the score scale at all — it only cares about rank order — which makes it a safer default for a project this size.
- **Reranking only the fused top candidates, not the whole corpus**: the cross-encoder is meaningfully slower per-comparison than BM25 or embedding similarity. Running it over all ~130 chunks for every query would still be fast enough on this tiny corpus, but doesn't scale, and doing the expensive step only after cheap methods have already narrowed the field is the standard, defensible pattern regardless of corpus size.
- **Gemini-based query transformation, with a local heuristic as fallback rather than the primary path**: an LLM call adds latency and cost to every single question compared to a pure rule-based splitter, but it's the only way to actually handle ambiguity the rules weren't written to anticipate - which is what AC-07 is asking for. Keeping the rule-based logic only as a fallback (not deleting it) means NFR-05's "fail gracefully" requirement is met for free: retrieval degrades to a less-capable-but-still-working state instead of breaking entirely if Gemini is unreachable.
- **One shared `llm/` package instead of a Gemini call embedded directly in `query_transform.py`**: `gemini_client.py` and `retry.py` don't know anything about query transformation specifically - they're generic. Phase 3 (generation) and Phase 4 (evaluation) will also need to call Gemini with retries, and building that as a shared utility now means those phases reuse it instead of each writing their own retry loop.
- **BM25 index rebuilt in memory on every `RetrievalPipeline.build()` call, rather than persisted**: BM25Okapi is fast to build even from scratch (well under a second for ~130 chunks), so persisting it separately would add complexity (another artifact to keep in sync with the corpus) for no real performance benefit at this corpus size.

---

## Phase 3 — Grounded Generation

### 1. What was built

- `src/brokerage_assistant/schemas/answer.py` — `GroundedAnswer` and `Citation`, the structured shape every answer must take.
- `src/brokerage_assistant/generation/prompt.py` — builds the actual prompt sent to Gemini: the four guardrail rules plus the retrieved clauses plus the user's question.
- `src/brokerage_assistant/generation/generate.py` — `generate_answer()`, the orchestrator that ties retrieval, the confidence gate, the Gemini call, and response validation together.
- `src/brokerage_assistant/generation/logging_utils.py` — logs every query/answer pair with obvious PII patterns masked out first.
- `src/brokerage_assistant/llm/json_utils.py` — a small helper (`strip_code_fence`) pulled out of Phase 2's `query_transform.py` so generation reuses it instead of copy-pasting it.
- Small additions to two Phase 2 files: `retrieval/reranker.py` gained `rerank_with_scores()` (keeps the cross-encoder score instead of discarding it), and `retrieval/pipeline.py` gained `retrieve_with_scores()` - both additive, the original `rerank()`/`retrieve()` still work exactly as before.
- `configs/config.yaml` / `config/loader.py` — a new `generation:` section (model, timeout, retries, backoff) and one new field, `retrieval.min_rerank_score`, which is explained below.
- `src/brokerage_assistant/cli.py` — the `query` command is no longer a stub; it actually runs a question through the whole system and prints the answer.
- `tests/test_schemas.py`, `tests/test_generation.py` — automated tests, including one real end-to-end Gemini test that's currently skipped (see Section 5 - no API key yet).
- `eval/samples/abstention_example.md` — a real, committed abstention example (see Section 3).

### 2. Why each piece exists

**Why does `GroundedAnswer` have a validator that can *reject* constructing an object, not just describe the fields?** Because "every answer must have a citation" is easy to say in a prompt and easy for a model to quietly ignore. Putting the rule inside the schema itself (via Pydantic's `model_validator`) means it's not just a request to the model anymore - if somehow a non-abstained answer with zero citations tried to get created anywhere in the code, it would fail immediately and loudly, rather than silently shipping a claim with no source.

**Why gate on retrieval confidence *before* calling Gemini, instead of just asking the model to decide whether to abstain?** Two reasons. First, it's a real safety net: if retrieval itself found nothing relevant, no prompt engineering can rescue that - the model would either have to admit it can't answer (which it should always do anyway, per the prompt) or risk making something up from general knowledge, which is exactly what AC-05 forbids. Checking the top rerank score first means the system doesn't even give the model the *opportunity* to guess. Second, it's cheaper: skipping the Gemini call entirely when retrieval already signals "nothing relevant here" saves an API call and some latency on every clearly out-of-scope question.

**Why validate citations against what was actually retrieved, instead of trusting whatever the model returns?** A model can hallucinate a citation just as easily as it can hallucinate an answer - it might return `{"doc_id": "MFO-99", "clause_id": "MFO-99.1"}` for a clause that doesn't exist, especially if it's under pressure to "always cite something." `_parse_llm_response()` cross-checks every returned citation's `(doc_id, clause_id)` pair against the chunks that were genuinely retrieved for this query; anything that doesn't match gets silently dropped. If *every* citation turns out fake, the answer is forced into abstention rather than being returned with an empty-but-claimed-grounded citation list. This closes a real gap: without this check, a model could satisfy the schema's "must have ≥1 citation" rule with a fabricated one.

**Why three separate abstention paths instead of one?** Each guards against a different failure mode, and they can't substitute for each other: (1) empty retrieval results - the corpus genuinely has nothing on this topic; (2) low-confidence retrieval - something came back, but the reranker doesn't think it's actually relevant (e.g. the weather-and-stock-tips example in Section 3); (3) generation failure - retrieval found good context, but the Gemini call itself failed, or its response was unparseable, or every citation it gave was fake. A system that only handled (1) would still risk fabricating answers to marginally-related or badly-answered questions.

### 3. How it actually works, step by step

For one incoming question, `generate_answer(query, pipeline, config)` does:

1. **Retrieve with scores** (`pipeline.retrieve_with_scores()`, from Phase 2) - runs the full hybrid retrieval + fusion + reranking pipeline, but keeps each result's cross-encoder score instead of discarding it.
2. **Confidence gate** - if there are no results, or the *best* result's score is below `config.retrieval.min_rerank_score` (currently -3.0, a starting point not yet empirically tuned), the function returns an abstained `GroundedAnswer` immediately. No Gemini call happens. This is exactly what the committed `eval/samples/abstention_example.md` demonstrates: a query about weather and stock tips scored -10.31, nowhere near the -3.0 cutoff.
3. **Build the prompt** (`prompt.py::build_prompt()`) - combines the four guardrail rules, the retrieved clauses (each labeled with its `doc_id`/`clause_id` so the model can cite them exactly), and the question into one prompt string.
4. **Call Gemini, with retries** - `generate_text()` (Phase 2's shared client) wrapped in `call_with_retry()` (Phase 2's shared retry helper). If every attempt fails, `generate_answer()` catches `GeminiCallFailed` and abstains.
5. **Parse and validate the response** (`_parse_llm_response()`) - expects a JSON object matching the prompt's contract; drops any citation that doesn't match a real retrieved chunk (see Section 2); if the model itself said `"abstained": true`, or if no valid citations survive, the function returns an abstained answer instead of whatever the model said.
6. **Log it** (`logging_utils.py`) - one log line per query, with the query text run through `mask_pii()` first (masks anything shaped like a PAN, a long digit sequence, or an email address).

### 4. AC / NFR / rubric coverage - pointing at the actual code

| Requirement | Where it's actually satisfied |
|---|---|
| **AC-02** (grounded answer + ≥1 citation) | `generation/generate.py::_parse_llm_response()` builds citations only from chunks that were genuinely retrieved; `schemas/answer.py`'s validator makes ≥1 citation structurally required for any non-abstained answer. |
| **AC-05** (abstain rather than fabricate) | Three triggers in `generate.py::generate_answer()`: empty retrieval, low rerank confidence (`config.retrieval.min_rerank_score`), and Gemini-call/parse failure. Proven by `tests/test_generation.py`'s three abstention tests, and by the real, committed `eval/samples/abstention_example.md`. |
| **AC-06** (validated structured output) | `schemas/answer.py::GroundedAnswer` - answer, citations, applicable_clause, threshold_or_timeline, required_action, confidence, all Pydantic-validated. Proven by `tests/test_schemas.py`. |
| **NFR-05** (retries + graceful fallback) | `generate_answer()` wraps the Gemini call in `llm/retry.py::call_with_retry()` (the same helper Phase 2 uses) and catches `GeminiCallFailed` to abstain rather than crash. Proven by `tests/test_generation.py::test_abstains_when_gemini_call_fails_after_retries` (forces failure via monkeypatch, no live call needed). |
| **NFR-08** (logging; no answer without provenance) | `generation/logging_utils.py::log_query_and_answer()`, called at the end of every `generate_answer()` run. "No answer without provenance" is enforced structurally by the AC-02 citation validator, not just by the logging. |
| **NFR-04** (externalized config) | `configs/config.yaml`'s new `generation:` section and `retrieval.min_rerank_score` - none of these values are hard-coded in `generate.py` or `prompt.py`. |
| **Rubric 7.4 - Generation & Grounding (15 marks)** | Clause-level citations: `_parse_llm_response()`. Faithfulness/abstention controls + committed refusal example: `prompt.py` + `eval/samples/abstention_example.md`. Structured output: `schemas/answer.py`. |

### 5. Design trade-offs, in plain terms

- **A retrieval-confidence threshold that hasn't been empirically tuned yet**: -3.0 was chosen as a conservative starting point based on how `cross-encoder/ms-marco-MiniLM-L-6-v2` tends to score unrelated vs. related pairs, not from measuring it against this corpus. It's already proven itself once (correctly abstaining on the weather/stock-tips example), but the real calibration - is -3.0 too strict, too lenient, exactly right - is Phase 4's job, using RAGAS and the failure-taxonomy analysis against the golden eval set.
- **Dropping hallucinated citations silently, rather than surfacing "the model tried to cite something fake"**: a stricter design might flag or log that specific failure mode distinctly. This version treats it the same as "the model gave no citations at all" - simpler, and the practical outcome (forced abstention) is the same either way, but it means the two situations aren't distinguishable later just from the returned answer alone (they are distinguishable in the log, though not labeled as such yet).
- **No live-Gemini sample output committed for the "normal grounded answer" case**: per explicit instruction, no `GOOGLE_API_KEY` is configured in this environment yet. Rather than hand-write a fake "model output" to fill that evidence gap, `eval/samples/abstention_example.md` documents exactly what's missing and how to produce it for real once a key is available. The abstention example that *is* committed didn't need faking - it's a genuine run of the real code against the real persisted store.
- **`min_rerank_score` lives on `RetrievalConfig`, not a new `GenerationConfig` field**: it's conceptually about generation's abstention behavior, but mechanically it's a property of the *retrieval* score scale (the cross-encoder's own score range), so it stays next to the other reranker settings it has to be interpreted alongside.

---

## Early addition: manual-testing Streamlit UI

Built right after Phase 3, pulled forward from Phase 5, purely as a manual-testing aid - not the formal Phase 5 interface deliverable, and not graded pipeline logic. `app/streamlit_app.py` is a thin chat UI (sidebar conversation list, in-memory only via `st.session_state`, no persistence) that calls `RetrievalPipeline.build()` and `generate_answer()` directly - no retrieval or generation logic is duplicated here. Each assistant message renders the full structured output (citations, applicable clause, threshold/timeline, required action, confidence), not just the answer text, and an abstained answer is shown as a warning rather than a normal message, so grounding can actually be eyeballed while testing. Run via `make ui`. Formal Phase 5 polish (README, cost/latency notes, final hygiene, and any further UI work) still happens in its normal place later.

---

## Phase 5 — Interface, Hygiene & Wrap-up

### 1. What was built

- `README.md` — rewritten from a one-line status stub into the real project documentation: overview, an ASCII architecture diagram, prerequisites, a full quick-start (venv, deps, `.env`, ingest, query, eval, UI), a project-structure tree, a key-results summary pulled from Phase 4's actual committed numbers, a secrets/config section, and links to every other doc.
- `docs/cost-latency-notes.md` — a concept-level cost/latency estimate (NFR-07), built from real numbers already on hand rather than a fresh benchmark: 17 real generation-call durations pulled straight from `logs/app.log` (Phase 4's latency logging), and token-size estimates derived from `generation/prompt.py`'s actual prompt construction (system instructions + up to `retrieval.top_k` retrieved clauses + question).
- `Makefile` fix — `make eval` previously called `python eval/run_eval.py` with no arguments, which would fail outright now that the harness requires `--model` (added in Phase 4 for cross-judge support). Fixed to pass `--model`/`--judge` with sensible defaults, overridable via `MODEL=`/`JUDGE=` — this is the actual command NFR-02's "single documented command" claim depends on, so it had to actually work, not just be documented as if it did.
- `docs/screenshots/` — a new folder (with a short README explaining what goes there) for the manually-captured UI screenshots showing a grounded answer and an abstention.
- `.env.example` audit — `GEMINI_COMPARISON_MODEL` still said `gemini-3.6-flash`, the model Phase 4 abandoned early on due to a 20-requests/day free-tier cap; updated to `gemini-3.1-flash-lite`, the model actually used for the comparison run.

### 2. Why each piece exists

**Why pull latency numbers from `logs/app.log` instead of running a fresh benchmark?** NFR-07 explicitly asks for a concept-level estimate, not formal benchmarking - and Phase 4's two full evaluation runs already generated real, representative timing data (every generation call's duration was logged). Re-running queries just to produce a number that already exists would be pure waste, especially given the free-tier quota discipline the whole project has maintained since Phase 4.

**Why did the traceability pass matter enough to run before writing the README, not after?** Running `grep` for every AC-NN/NFR-NN id across `specs/`, `docs/`, `src/`, `tests/`, and `eval/` first - before writing anything - surfaced two real gaps: NFR-02 (the single-command requirement) had no reference anywhere except a bare Makefile comment, and NFR-01 (no secrets committed) was only mentioned in this file, which explicitly says it isn't graded evidence. Knowing that going in meant the README could be written to close both gaps on purpose (an explicit "Secrets & Configuration" section, an NFR-02-tagged quick-start), rather than writing the README first and hoping it happened to cover everything.

**Why fix the Makefile instead of just documenting the correct raw command in the README?** The whole point of NFR-02 is "single documented command" - if the README's own quick-start pointed at a `make eval` that would actually fail (missing a required CLI argument), that's not satisfying the requirement, it's contradicting it while looking like it satisfies it. The fix is small (pass through `--model`/`--judge` with defaults) and doesn't touch `run_eval.py`'s actual logic at all.

### 3. AC / NFR / rubric coverage - pointing at the actual code

| Requirement | Where it's actually satisfied |
|---|---|
| **NFR-02** (single documented command, README quick-start) | `README.md`'s Quick-Start section; `Makefile`'s `ingest`/`query`/`eval`/`ui` targets, all now actually runnable as documented. |
| **NFR-07** (cost/latency, concept level) | `docs/cost-latency-notes.md`, built from real logged latency data and real prompt-size estimates. |
| **NFR-01** (no secrets committed) | `README.md`'s Secrets & Configuration section, now a real graded-evidence reference (previously only mentioned in this non-graded file); `.env.example` audited and corrected to match the models actually in use. |
| **Rubric 7.6** (remaining marks: reproducibility/secrets, cost & latency) | `README.md` + `docs/cost-latency-notes.md` + the corrected `.env.example`. |
| **8.1 Mandatory checklist** | README quick-start closes out the last unchecked mandatory item from Phase 1-4's work. |

### 4. Design trade-offs, in plain terms

- **A concept-level cost/latency note instead of a real benchmark**: the explicit instruction (NFR-07's wording) is "no benchmarking required" - building a proper load-test harness here would be solving a problem nobody asked to have solved, at the cost of time and a chunk of the free-tier daily quota that Phase 4 already had to carefully budget.
- **`docs/screenshots/` created with a placeholder README rather than left undocumented**: git doesn't track empty folders, and the main README links to this folder - a folder that doesn't exist yet (screenshots are captured manually, outside this session) would be a dead link. The placeholder README explains exactly what belongs there and why, so the link resolves to something useful even before the images are added.
- **`docs/PLAN.md` deliberately not deleted yet**: the plan's own Phase 5 checklist says to delete it at this point, but final review of the whole build is still in progress - deleting a working reference document before that review is done risks losing a document that's still actively useful, for a cleanup step that costs nothing to defer a little longer.
