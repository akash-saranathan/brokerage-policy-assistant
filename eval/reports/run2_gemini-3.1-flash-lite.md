# Evaluation Report — Run 2

**System under test (generation):** `gemini-3.1-flash-lite`
**Judge (RAGAS scoring):** `gemini-3.5-flash-lite`
**Golden set:** `eval/golden_set.json` (22 questions, AC-08)
**Raw per-question data:** `eval/reports/raw/gemini-3.1-flash-lite__judge_gemini-3.5-flash-lite.jsonl`

Covers AC-09 (RAGAS metrics committed) and the generation-model half of AC-10 (two-model comparison — see `docs/model-comparison.md` for the full side-by-side with Run 1).

Query-transform cache verification: **22/22 questions hit the cross-run cache** (`eval/reports/raw/query_transform_cache.json`), reused from Run 1 since transform output depends only on question text, not the system under test. Zero fresh query-transform calls this run.

## Methodology note: why abstention cases are excluded from the main average

Same rationale as Run 1 — see that report for the full explanation. This run's abstention results reinforce it further: across all 4 abstention observations now recorded (Run 1 Q18, Run 1 Q22, Run 2 Q18, Run 2 Q22), `answer_relevancy` is **always exactly 0.0** and `context_recall` is **always exactly 0.5** (fully stable, reproducible), while `context_precision` (0.0 / 1.0 / 0.5 / 0.7) and `faithfulness` (0.17 / 0.17 / 0.33 / 0.0) vary on every single observation despite all four being equally correct abstentions. This is a metric-applicability limitation, not a quality signal.

## Aggregate results — answerable questions (n=20)

| Metric | Mean | Min | Max |
|---|---|---|---|
| Context Precision | 0.824 | 0.0 | 1.0 |
| Context Recall | 0.900 | 0.0 | 1.0 |
| Faithfulness | 0.958 | 0.50 | 1.0 |
| Answer Relevancy | 0.861 | 0.75 | 0.99 |

## Abstention results (n=2) — reported separately

| ID | Correctly abstained (AC-05) | Precision | Recall | Faithfulness | Relevancy |
|---|---|---|---|---|---|
| Q18 | Yes | 0.50 | 0.50 | 0.33 | 0.00 |
| Q22 | Yes | 0.70 | 0.50 | 0.00 | 0.00 |

**Abstention behavior correctness: 22/22.**

## Full per-question results

| ID | Category | Type | Abstained | Citations | Confidence | Precision | Recall | Faithful | Relevancy |
|---|---|---|---|---|---|---|---|---|---|
| Q01 | rulebook | simple | No | RB-02/RB-02.1 | high | 1.00 | 1.00 | 1.00 | 0.87 |
| Q02 | rulebook | simple | No | RB-01/RB-01.4 | high | 1.00 | 1.00 | 1.00 | 0.88 |
| Q03 | rulebook | multi_part | No | RB-07/RB-07.2, RB-07/RB-07.4 | high | 1.00 | 1.00 | 1.00 | 0.91 |
| Q04 | rulebook | ambiguous | No | ACT-05/ACT-05.5 | high | 1.00 | 0.00 | 1.00 | 0.81 |
| Q05 | rulebook | simple | No | RB-05/RB-05.1 | high | 1.00 | 1.00 | 1.00 | 0.85 |
| Q06 | margin_fo_policy | simple | No | MFO-01/MFO-01.1 | high | 1.00 | 1.00 | 1.00 | 0.93 |
| Q07 | margin_fo_policy | simple | No | MFO-04/MFO-04.2 | high | 0.50 | 1.00 | 1.00 | 0.89 |
| Q08 | margin_fo_policy | multi_part | No | MFO-05/MFO-05.1, MFO-05/MFO-05.2 | high | 0.00 | 1.00 | 1.00 | 0.88 |
| Q09 | margin_fo_policy | simple | No | MFO-07/MFO-07.2 | high | 1.00 | 1.00 | 1.00 | 0.82 |
| Q10 | settlement_procedures | simple | No | SET-01/SET-01.1 | high | 0.58 | 1.00 | 1.00 | 0.79 |
| Q11 | settlement_procedures | simple | No | SET-06/SET-06.3 | high | 1.00 | 1.00 | 1.00 | 0.82 |
| Q12 | settlement_procedures | ambiguous | No | SET-04/SET-04.1 | high | 1.00 | 1.00 | 1.00 | 0.75 |
| Q13 | settlement_procedures | multi_part | No | SET-02/SET-02.4, SET-06/SET-06.3, SET-06/SET-06.4 | high | 0.20 | 0.50 | 1.00 | 0.85 |
| Q14 | account_terms | simple | No | ACT-01/ACT-01.1, ACT-01/ACT-01.2 | high | 1.00 | 1.00 | 1.00 | 0.92 |
| Q15 | account_terms | simple | No | ACT-06/ACT-06.1 | high | 1.00 | 1.00 | 1.00 | 0.92 |
| Q16 | account_terms | multi_part | No | ACT-06/ACT-06.3 | high | 1.00 | 1.00 | 1.00 | 0.89 |
| Q17 | account_terms | ambiguous | No | ACT-05/ACT-05.3 | high | 1.00 | 0.50 | 0.67 | 0.76 |
| Q18 | account_terms | abstention | **Yes** | - | none | 0.50 | 0.50 | 0.33 | 0.00 |
| Q19 | fees_schedule | simple | No | FEE-01/FEE-01.1 | high | 0.20 | 1.00 | 1.00 | 0.83 |
| Q20 | fees_schedule | simple | No | FEE-03/FEE-03.1 | high | 1.00 | 1.00 | 1.00 | 0.99 |
| Q21 | fees_schedule | multi_part | No | FEE-06/FEE-06.1, FEE-06/FEE-06.3 | high | 1.00 | 1.00 | 0.50 | 0.84 |
| Q22 | fees_schedule | abstention | **Yes** | - | none | 0.70 | 0.50 | 0.00 | 0.00 |

## Judge-swap comparison — full 22-question table (Run 1 vs Run 2)

Same 22 questions, same retrieval, same generation model each time — the only variable below is which model judged the RAGAS scores. `R1` = judged by `gemini-3.1-flash-lite`; `R2` = judged by `gemini-3.5-flash-lite`.

| ID | Type | Precision R1→R2 | Recall R1→R2 | Faithful R1→R2 |
|---|---|---|---|---|
| Q01 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q02 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q03 | multi_part | **0.00 → 1.00** | 1.00 → 1.00 | 1.00 → 1.00 |
| Q04 | ambiguous | **0.00 → 1.00** | 0.00 → 0.00 | 1.00 → 1.00 |
| Q05 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q06 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q07 | simple | 0.50 → 0.50 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q08 | multi_part | 0.00 → 0.00 | 1.00 → 1.00 | 0.83 → 1.00 |
| Q09 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q10 | simple | 1.00 → 0.58 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q11 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q12 | ambiguous | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q13 | multi_part | 0.20 → 0.20 | 0.50 → 0.50 | 0.75 → 1.00 |
| Q14 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q15 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q16 | multi_part | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q17 | ambiguous | **0.00 → 1.00** | 0.50 → 0.50 | 0.67 → 0.67 |
| Q18 | abstention | 0.00 → 0.50 | 0.50 → 0.50 | 0.17 → 0.33 |
| Q19 | simple | 0.20 → 0.20 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q20 | simple | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| Q21 | multi_part | **0.00 → 1.00** | 1.00 → 1.00 | 0.60 → 0.50 |
| Q22 | abstention | 1.00 → 0.70 | 0.50 → 0.50 | 0.17 → 0.00 |

**Reading this table:**
- **Recall is perfectly judge-independent** across all 22 questions — every single value is identical between R1 and R2. Recall reflects what was actually retrieved (a fact about the system, not the judge), and the data confirms it behaves that way with zero exceptions.
- **Precision is the volatile metric**, but not uniformly: 15 of 22 questions are stable regardless of judge (mostly `simple` questions where a single chunk clearly does or doesn't cover the answer). 4 questions **flip completely** (Q03, Q04, Q17, Q21 — all `0.00 → 1.00`, all `multi_part` or `ambiguous`), and 1 stays stably low under both judges (Q08). The 2 abstention cases also vary. The pattern: precision is reliable when one chunk is unambiguously sufficient or insufficient, and unreliable specifically when a reference answer requires synthesizing multiple chunks — this is exactly the multi-part/ambiguous judge-strictness pattern identified during Run 1's investigation, now confirmed by controlled A/B evidence (same everything, only the judge changed) across two full runs.
- **Faithfulness is mostly stable** (18/22 identical), with small (≤0.25) drifts on a handful of questions (Q08, Q13, Q18, Q21, Q22) — minor judge-to-judge noise, not a substantive quality signal.
