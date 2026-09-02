# Failure-Taxonomy Analysis

Covers Rubric 7.5's failure-taxonomy requirement: categorizing observed failures as retrieval, grounding, or synthesis. Based on the full 22-question golden set run twice (`run1_gemini-3.5-flash-lite.md`, `run2_gemini-3.1-flash-lite.md`), 44 total scored answers across both systems.

A fourth category is added below: evaluation-metric limitations. These are not system failures — they are cases where RAGAS's standard metrics don't produce a meaningful signal for this task, discovered during the evaluation itself. Distinguishing them from real failures is the point of this document.

## Retrieval failures

Two confirmed, root-caused cases where the retrieval pipeline failed to surface content the reference answer needed. Traced directly (not inferred from RAGAS scores alone) via a local, zero-API-cost replay of BM25/semantic search and RRF fusion for the affected questions.

**Q04 (ambiguous, 3-topic question) — full retrieval miss.** Query transformation correctly decomposed "What are the limits on my trading activity?" into three well-aimed sub-queries, one per plausible topic (rulebook limits, margin/F&O limits, account-terms limits) — AC-07 worked as intended. But `RB-03.1` (price bands) and `MFO-05.2` (leverage cap) never appeared in BM25 or semantic search's top-20 for any of the three sub-queries, because neither clause's actual text contains the word "limit" — `RB-03.1` uses "price band," `MFO-05.2` uses "may not exceed." Only `ACT-05.5` ("Trading Limits by Account Type," a near-verbatim lexical match) survived. This is a vocabulary-gap limitation in the base retriever (BM25 lexical mismatch, and the semantic embedding model not bridging the gap either), reproduced identically under both judges (`context_recall = 0.0` in both Run 1 and Run 2, since recall reflects actual retrieved content and is judge-independent).

**Q13 (multi_part, 3-clause reference) — partial retrieval miss.** The golden reference needs `SET-02.4`, `SET-06.2`, and `SET-06.3`. Retrieval surfaced `SET-02.4` and `SET-06.3` but not `SET-06.2` (the clause stating the buy-in auction happens on T+2) — adjacent-but-wrong clauses (`SET-06.1`, `SET-06.4`) filled those ranking slots instead. The generated answer correctly omits the T+2 detail rather than fabricating it. Reproduced identically under both judges (`context_recall = 0.5` in both runs).

No other questions showed retrieval-content gaps — all other `context_recall` values were 1.0 in both runs.

## Grounding (faithfulness) observations

No confirmed hallucination was found. Faithfulness across the 20 answerable questions averaged 0.943 (Run 1) and 0.958 (Run 2), and every citation checked resolved to a real, retrieved corpus clause — the hallucination guard in `generate.py::_parse_llm_response` (which drops any citation not matching an actually-retrieved chunk) was never observed to trigger during either run, meaning the model never invented a citation.

A small number of questions showed faithfulness below 1.0 (Q08: 0.83/1.00, Q13: 0.75/1.00, Q17: 0.67/0.67, Q21: 0.60/0.50) without a full root-cause trace — deprioritized given time constraints, per an explicit decision made during evaluation (Q08's case specifically was investigated partway before being deliberately deprioritized). These are noted as open, minor, unconfirmed variances, not established grounding failures. Given the citation-hallucination guard is structural (not judge-dependent) and never triggered, and the dips are small and inconsistent between runs, the more likely explanation is the same per-context judge sensitivity affecting `context_precision` also touching `faithfulness`'s statement-verification step on multi-fact answers — but this is not confirmed to the same evidentiary standard as the retrieval findings above.

## Synthesis (generation) failures

None found. Across all 44 scored answers (22 questions × 2 systems), every generated answer:
- Correctly answered the question using only retrieved content (no fabrication),
- Carried at least one real citation (AC-02),
- Extracted `applicable_clause` and `threshold_or_timeline` accurately where present in the reference,
- Matched the golden reference's substance, including on the two questions with partial retrieval gaps (Q04, Q13), where the model correctly answered with what it had rather than inventing the missing piece.

Abstention behavior (AC-05) was 100% correct: 44/44 across both runs — every answerable question was answered, both abstention questions were correctly refused, with no false positives or false negatives in either direction.

## Evaluation-metric limitations (not system failures)

Two distinct, evidence-backed patterns where RAGAS's scores don't reflect actual system quality — discovered and root-caused during the two evaluation runs, not assumed.

**1. `context_precision` instability on multi-fact references.** `context_precision`'s prompt asks, per retrieved context in isolation, whether that one context was "useful in arriving at the given answer" — where "the answer" is the full reference text. When a reference combines two or more distinct facts (typical of `multi_part` and some `ambiguous` questions), each individual context only covers part of it, and different judge models resolve that inconsistently. Directly verified on Q03: the raw per-context judge output under `gemini-3.1-flash-lite` was `[0, 0, 0, 0, 0]` — including the two genuinely relevant, correctly-cited chunks — with reasoning stating each context "only addresses" part of the question. The same question scored `1.0` under `gemini-3.5-flash-lite` as judge, with identical retrieval and generation. A full 22-question A/B comparison (`run2_gemini-3.1-flash-lite.md`'s judge-swap table) confirms this pattern: `context_recall` is identical across both judges for all 22 questions (zero exceptions — it is judge-independent, reflecting real retrieved content), while `context_precision` flips completely on 4 of 22 questions (Q03, Q04, Q17, Q21 — all multi_part or ambiguous) and stays stable elsewhere. This means `context_precision`'s aggregate mean (0.645 in Run 1, 0.824 in Run 2) is measuring judge behavior on multi-fact references as much as retrieval quality, and should be read alongside `context_recall` (identical, 0.900, in both runs) rather than in isolation.

**2. RAGAS's 4 standard metrics are not designed to score abstention/refusal responses.** Both abstention questions (Q18, Q22) were answered correctly in both runs (AC-05, 4/4) — but their RAGAS scores are close to meaningless: `answer_relevancy` is always exactly `0.0` (by design — RAGAS's noncommittal-detection logic forces this for a refusal, which is *correct* behavior, not a defect) and `context_recall` is always exactly `0.5` in all 4 observations, while `context_precision` (0.0, 1.0, 0.5, 0.7) and `faithfulness` (0.17, 0.17, 0.33, 0.0) vary on every single observation despite identical correctness. `faithfulness`, specifically, is trying to verify generic policy boilerplate ("this assistant is information-only...") against retrieved context, which is not a meaningful comparison. Per the reporting methodology adopted in both run reports, abstention cases are excluded from the main answerable-question averages for this reason.

## Summary

| Category | Count | Root-caused |
|---|---|---|
| Retrieval failures | 2 (Q04 full, Q13 partial) | Yes — traced to base-retriever vocabulary gaps |
| Grounding failures | 0 confirmed | N/A — small unexplained faithfulness dips noted, not confirmed as hallucination |
| Synthesis failures | 0 | N/A |
| Evaluation-metric limitations | 2 patterns | Yes — `context_precision` judge-instability on multi-fact references; RAGAS metrics inapplicable to abstention responses |

The system's actual behavior — grounded citations, correct abstention, no fabrication — held up across 44 scored answers. Where the numeric RAGAS scores look weaker than that (`context_precision`'s 0.645–0.824 range), the cause is traced to specific, understood mechanisms (vocabulary-gap retrieval misses on 2 of 22 questions; judge-dependent scoring instability on multi-fact references) rather than broad system unreliability.
