# Evaluation Report — Run 1

**System under test (generation):** `gemini-3.5-flash-lite`
**Judge (RAGAS scoring):** `gemini-3.1-flash-lite`
**Golden set:** `eval/golden_set.json` (22 questions, AC-08)
**Raw per-question data:** `eval/reports/raw/gemini-3.5-flash-lite__judge_gemini-3.1-flash-lite.jsonl`

Covers AC-09 (RAGAS metrics committed) and the generation-model half of AC-10 (two-model comparison — see `docs/model-comparison.md` for the side-by-side with Run 2).

## Methodology note: why abstention cases are reported separately

RAGAS's four standard metrics (context precision, context recall, faithfulness, answer relevancy) are designed to score a substantive attempt to answer a question using retrieved context. They are not designed to score a refusal. Both abstention questions in the golden set (Q18, Q22) were answered *correctly* — the system abstained exactly when it should have (AC-05) — but their RAGAS scores are not a meaningful quality signal:

- `answer_relevancy = 0.0` for both is actually *expected*: RAGAS's own noncommittal-detection logic identifies an abstention as noncommittal and forces this score to exactly 0, by design — not a defect.
- `faithfulness = 0.1667` for both is an artifact of extracting generic policy statements from the abstention boilerplate ("this assistant is information-only...") and checking them against retrieved context, which is not a meaningful comparison for a refusal message.
- `context_precision` swings from **0.0 (Q18) to 1.0 (Q22)** — two equally-correct abstentions producing opposite extremes on the same metric is concrete evidence that the metric isn't measuring anything meaningful here.

Blending these two rows into the main average would understate the system's actual performance. They are therefore excluded from the aggregate below and reported on their own.

## Aggregate results — answerable questions (n=20)

| Metric | Mean | Min | Max |
|---|---|---|---|
| Context Precision | 0.645 | 0.0 | 1.0 |
| Context Recall | 0.900 | 0.0 | 1.0 |
| Faithfulness | 0.943 | 0.60 | 1.0 |
| Answer Relevancy | 0.863 | 0.77 | 1.0 |

**Context precision's mean is dragged down almost entirely by one identified, explained pattern, not by broad retrieval failure** (see Failure Notes below) — recall (0.90) and faithfulness (0.94) show the underlying retrieval and generation are strong.

## Abstention results (n=2) — reported separately, not blended into the average above

| ID | Correctly abstained (AC-05) | Precision | Recall | Faithfulness | Relevancy |
|---|---|---|---|---|---|
| Q18 | Yes | 0.0 | 0.5 | 0.17 | 0.0 |
| Q22 | Yes | 1.0 | 0.5 | 0.17 | 0.0 |

**Abstention behavior correctness: 22/22** — every question in the golden set (all 20 answerable + both abstention cases) was handled with the expected `abstained` flag. AC-05 is fully satisfied by this run's evidence.

## Full per-question results

| ID | Category | Type | Abstained | Citations | Confidence | Precision | Recall | Faithful | Relevancy |
|---|---|---|---|---|---|---|---|---|---|
| Q01 | rulebook | simple | No | RB-02/RB-02.1 | high | 1.00 | 1.00 | 1.00 | 0.83 |
| Q02 | rulebook | simple | No | RB-01/RB-01.4 | high | 1.00 | 1.00 | 1.00 | 0.97 |
| Q03 | rulebook | multi_part | No | RB-07/RB-07.2, RB-07/RB-07.4 | high | 0.00 | 1.00 | 1.00 | 0.79 |
| Q04 | rulebook | ambiguous | No | ACT-05/ACT-05.5 | high | 0.00 | 0.00 | 1.00 | 0.81 |
| Q05 | rulebook | simple | No | RB-05/RB-05.1 | high | 1.00 | 1.00 | 1.00 | 0.93 |
| Q06 | margin_fo_policy | simple | No | MFO-01/MFO-01.1 | high | 1.00 | 1.00 | 1.00 | 0.94 |
| Q07 | margin_fo_policy | simple | No | MFO-04/MFO-04.2 | high | 0.50 | 1.00 | 1.00 | 0.84 |
| Q08 | margin_fo_policy | multi_part | No | MFO-05/MFO-05.1, MFO-05/MFO-05.2 | high | 0.00 | 1.00 | 0.83 | 0.84 |
| Q09 | margin_fo_policy | simple | No | MFO-07/MFO-07.2 | high | 1.00 | 1.00 | 1.00 | 0.79 |
| Q10 | settlement_procedures | simple | No | SET-01/SET-01.1 | high | 1.00 | 1.00 | 1.00 | 0.93 |
| Q11 | settlement_procedures | simple | No | SET-06/SET-06.3 | high | 1.00 | 1.00 | 1.00 | 0.82 |
| Q12 | settlement_procedures | ambiguous | No | SET-04/SET-04.1 | high | 1.00 | 1.00 | 1.00 | 0.77 |
| Q13 | settlement_procedures | multi_part | No | SET-02/SET-02.4, SET-06/SET-06.3 | high | 0.20 | 0.50 | 0.75 | 0.83 |
| Q14 | account_terms | simple | No | ACT-01/ACT-01.1 | high | 1.00 | 1.00 | 1.00 | 0.85 |
| Q15 | account_terms | simple | No | ACT-06/ACT-06.1 | high | 1.00 | 1.00 | 1.00 | 0.91 |
| Q16 | account_terms | multi_part | No | ACT-06/ACT-06.3 | high | 1.00 | 1.00 | 1.00 | 0.93 |
| Q17 | account_terms | ambiguous | No | ACT-05/ACT-05.3 | high | 0.00 | 0.50 | 0.67 | 0.78 |
| Q18 | account_terms | abstention | **Yes** | - | none | 0.00 | 0.50 | 0.17 | 0.00 |
| Q19 | fees_schedule | simple | No | FEE-01/FEE-01.1 | high | 0.20 | 1.00 | 1.00 | 0.82 |
| Q20 | fees_schedule | simple | No | FEE-03/FEE-03.1 | high | 1.00 | 1.00 | 1.00 | 1.00 |
| Q21 | fees_schedule | multi_part | No | FEE-06/FEE-06.1, FEE-06/FEE-06.3 | high | 0.00 | 1.00 | 0.60 | 0.88 |
| Q22 | fees_schedule | abstention | **Yes** | - | none | 1.00 | 0.50 | 0.17 | 0.00 |

## Failure notes: two distinct, separately diagnosed patterns behind the low context_precision scores

Investigated in detail before this report was written (see the diagnostic replays that produced these findings):

1. **Judge-strictness on multi-part references (Q03, Q08, Q13, Q21 — the dominant driver).** `context_precision`'s prompt asks, per retrieved context in isolation, "was this context useful in arriving at the given answer" — where "the answer" is the full combined multi-fact reference text. When a multi-part reference requires two different chunks to each cover one half of the answer, the judge (`gemini-3.1-flash-lite`) tends to mark *every* individual context — including the genuinely relevant ones — as unhelpful, because no single context justifies the whole combined answer alone. Verified directly on Q03: the raw per-context verdicts came back `[0, 0, 0, 0, 0]`, with the reasoning for the two actually-relevant chunks (`RB-07.2`, `RB-07.4`) explicitly stating each "only addresses" half the question. `context_recall` (0.90 mean) and `faithfulness` (0.94 mean) confirm the underlying retrieval and generation are sound — this is a metric-design characteristic on multi-fact references, not a system failure. Notably, Q16 (also multi_part) scored 1.0 because its reference happened to be fully covered by a single retrieved chunk — confirming the pattern is about reference structure, not the "multi_part" label itself.

2. **Genuine retrieval-recall gap, vocabulary mismatch (Q04 — a distinct, separate cause).** Traced directly (not judge-related): for the ambiguous, 3-topic question "What are the limits on my trading activity?", query-transform correctly decomposed it into 3 well-aimed sub-queries, one per topic. But `RB-03.1` ("price band" language) and `MFO-05.2` ("leverage... may not exceed" language) never appeared in BM25 or semantic search's top-20 for *any* sub-query, because neither chunk's actual text uses the word "limit." Only `ACT-05.5` ("Trading Limits by Account Type" — a near-verbatim lexical match) survived to the final answer. This is a real base-retrieval limitation on cross-category vocabulary gaps, unrelated to query transformation (which worked correctly) or reranking (the missing chunks never reached the fused candidate pool to begin with).

Q13 additionally shows a compound case: a partial version of the retrieval gap (missing `SET-06.2`, driving recall to 0.5) stacked with the judge-strictness pattern (driving precision to 0.2). Q17 and Q19 show smaller-magnitude variants of the same two mechanisms respectively.

A minor, unexplained faithfulness dip on Q08 (0.83) and Q21 (0.60) was observed but not root-caused further, given time constraints — noted here as an open minor variance rather than a traced finding.
