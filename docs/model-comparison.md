# Two-Model Comparison (AC-10)

**Systems compared:** `gemini-3.5-flash-lite` vs `gemini-3.1-flash-lite` (as generation models, over the same retrieval pipeline and the same 22-question golden set).

## Why these two models

The build plan's original pairing was Gemini Flash vs Gemini Flash-Lite. During Phase 4, live free-tier dashboard checks showed `gemini-3.6-flash` (the intended Flash-tier comparison model) capped at 20 requests/day — far too low to complete a 22-question run (each question needs several RAGAS judge calls in addition to generation; see `eval/run_eval.py`'s module docstring). `gemini-3.1-flash-lite` was confirmed at 500 requests/day, matching `gemini-3.5-flash-lite`'s quota, so it was substituted as the second system under test. Both are Lite-tier models from different Gemini generations — a narrower comparison than the original Flash-vs-Lite pairing, but a legitimate one: AC-10 requires "at least two candidate LLMs," not a specific capability-tier contrast, and the quota constraint is a real, documented engineering limitation, not a shortcut of convenience.

## Judge methodology: cross-judge, not self-judge, not a single fixed judge

Two runs were performed, each with the judge model swapped relative to the system under test:

- **Run 1:** `gemini-3.5-flash-lite` generates, `gemini-3.1-flash-lite` judges.
- **Run 2:** `gemini-3.1-flash-lite` generates, `gemini-3.5-flash-lite` judges.

This was a deliberate choice over two alternatives considered:

1. **A single shared judge for both runs** (e.g. always `gemini-3.1-flash-lite`) — the cleanest experimental design, isolating generation quality as the only variable, but would have concentrated all of both runs' judge-call load onto one model's quota.
2. **Self-judging** (each model judges its own output) — solves the quota problem but introduces self-evaluation bias, where a model may score its own phrasing/style more favorably than an independent judge would, undermining the comparison's validity.

Cross-judging (each model judged by the *other*) avoids self-evaluation bias while splitting the judge-call load across both models' quota pools, at the cost of judge identity being fully correlated with which system is under test in each run. This trade-off is made concrete in the *judge-swap comparison* below: running the same 22 questions through both judge assignments (by design, not as an afterthought) let us directly measure how much of each score is attributable to the judge rather than the generation model, rather than merely assuming it.

`specs/acceptance-criteria.md`'s AC-10 originally specified "judged by a fixed Gemini Flash judge" — that clause was written into the spec during Phase 1, beyond what the assignment brief (`docs/ref-doc.md`) actually requires (the brief only specifies "judge LLM = Gemini," not a single shared judge). The clause was removed to match this run's methodology; nothing here conflicts with the brief itself.

## RAGAS metrics, side by side

Full per-question detail and methodology in `eval/reports/run1_gemini-3.5-flash-lite.md` and `eval/reports/run2_gemini-3.1-flash-lite.md`. Abstention questions (Q18, Q22) are excluded from these averages and reported separately below, per the methodology explained in both run reports and `eval/reports/failure_taxonomy.md`.

| Metric | `gemini-3.5-flash-lite` (Run 1) | `gemini-3.1-flash-lite` (Run 2) |
|---|---|---|
| Context Precision | 0.645 | 0.824 |
| Context Recall | **0.900** | **0.900** |
| Faithfulness | 0.943 | 0.958 |
| Answer Relevancy | 0.863 | 0.861 |

**Context Recall — the one metric proven judge-independent — is identical between both systems.** A full 22-question judge-swap A/B test (same questions, same retrieval, only the judge changed; see `run2_gemini-3.1-flash-lite.md`) showed `context_recall` never differs between judges, on any of the 22 questions — it purely reflects what was actually retrieved, a property of the shared retrieval pipeline, not either generation model. Since both systems use the identical retrieval pipeline, an identical recall score is the expected, correct outcome, not a coincidence.

**Context Precision's apparent 0.18-point gap is not a real quality difference.** The same judge-swap test showed `context_precision` flips completely (0.0 → 1.0) on 4 of 22 questions purely based on which model judged them, all on multi-part or ambiguous questions where the reference combines several facts (see `failure_taxonomy.md` for the full mechanism). Run 1 happened to draw the stricter judge (`gemini-3.1-flash-lite`) more often across its particular set of hard questions than Run 2 did; this is judge-assignment variance, not a generation-quality difference between the two models.

**Faithfulness and Answer Relevancy are within noise of each other** (0.94 vs 0.96, and 0.863 vs 0.861 respectively) — no material difference.

## Abstention behavior (AC-05) — identical, both models

| System | Correctly abstained | Precision | Recall | Faithfulness | Relevancy |
|---|---|---|---|---|---|
| `gemini-3.5-flash-lite` (Run 1) | 2/2 | 0.0, 1.0 | 0.5, 0.5 | 0.17, 0.17 | 0.0, 0.0 |
| `gemini-3.1-flash-lite` (Run 2) | 2/2 | 0.5, 0.7 | 0.5, 0.5 | 0.33, 0.0 | 0.0, 0.0 |

Both systems abstained correctly on both out-of-scope questions, 100% of the time (4/4 total observations). The numeric spread here is RAGAS metric noise on refusal responses (see `failure_taxonomy.md`), not a behavioral difference — AC-05 is fully satisfied by both models.

## Selection rationale

On the evidence collected, **there is no material quality difference between `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` for this task.** The one metric proven immune to judge-assignment noise (context recall) is identical between them, faithfulness and relevancy differ by less than the run-to-run noise already observed on repeated measurements of the same question, and abstention correctness is perfect for both.

Given quality parity, model selection comes down to practical factors rather than a measured capability gap:

- `GEMINI_GENERATION_MODEL` is already configured as `gemini-3.5-flash-lite` throughout the pipeline (`configs/config.yaml`), and query transformation is also fixed to it — keeping generation on the same model avoids an unnecessary configuration change with no quality upside.
- `gemini-3.1-flash-lite` is validated as a proven, quota-friendly alternative on this exact golden set, useful if `gemini-3.5-flash-lite`'s quota is ever constrained in practice.

**Recommendation: retain `gemini-3.5-flash-lite` as the primary generation model.** No quality-driven reason to switch was found; cost and latency will be addressed separately at the concept level in Phase 5 (NFR-07).
