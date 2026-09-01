# Business Case: Brokerage Rules & Trading Policy Assistant

This document describes the solution built in this repository. It is not the assignment brief — the original problem statement is kept separately at [`docs/ref-doc.md`](ref-doc.md) for reference only and is excluded from graded evidence.

## Problem

Brokerage support and operations staff field a constant stream of questions about trading rules, margin and F&O (futures & options) policy, settlement and payout timelines, account-opening and trading terms, and fee schedules. Answering these correctly requires pulling the exact clause from the right policy document — get it wrong, and staff either give incorrect guidance to a client or spend time escalating a question a rulebook already answers.

Two failure modes make this hard to solve with a generic chatbot:

1. **Unsupported answers are dangerous.** A plausible-sounding but wrong margin requirement or settlement timeline is worse than no answer at all — the assistant must be able to say "the corpus doesn't cover this" rather than guess.
2. **Answers need to be checkable.** A support agent (or the client they're helping) needs to see which document and clause an answer came from, not just trust the assistant's word.

This project builds a Retrieval-Augmented Generation (RAG) system that addresses both: it answers only from a defined corpus, cites the specific clause it drew from, and abstains when the corpus doesn't support a confident answer.

## Target Users

- **Brokerage support staff** — front-line agents who need a fast, checkable answer to route client questions correctly, without personally memorizing every rulebook clause.
- **Trading operations staff** — need quick lookup of margin/F&O thresholds, settlement timelines, and payout procedures during day-to-day processing.
- **Compliance-adjacent reviewers** — need to confirm that a support answer was actually grounded in policy, via the citation trail, after the fact.

Out of scope: retail clients placing trades directly, and any use of this assistant's output as a substitute for licensed legal or financial advice (see Guardrails below).

## Corpus Description

The corpus is entirely synthetic — no real client, account, or trade data, and no data belonging to any real organization. It consists of 30-40 short, clause-numbered documents (150-400 words each, 4-8 numbered clauses per document) split across five categories, 6-8 documents per category:

| Category | Covers |
|---|---|
| `rulebook/` | A synthetic exchange rulebook analogue — order types, execution rules, circuit breakers, trading session rules |
| `margin_fo_policy/` | Margin and F&O (futures & options) policy — span margin, exposure margin, leverage limits, mark-to-market |
| `settlement_procedures/` | Both settlement **and** payout — T+N settlement cycles, securities pay-in/pay-out, funds payout timelines |
| `account_terms/` | Both account-opening **and** trading terms — KYC requirements, account activation, order placement terms |
| `fees_schedule/` | Brokerage rates, statutory charges (STT, stamp duty), transaction and DP charges |

Each document carries a unique `doc_id`, a `doc_type`, and numbered clauses (e.g. `RB-01.3`) so every retrieved passage can be cited down to the exact clause, not just the source document.

## Domain Guardrails

The assistant's behavior is bound by a documented policy (see [`docs/guardrail-policy.md`](guardrail-policy.md)):

- **Citation-required** — every answer carries at least one clause-level citation back to the corpus.
- **Abstention-preferred** — when retrieved context doesn't support a confident answer, the assistant says so rather than fabricating.
- **Information-only** — the assistant surfaces applicable rules and clauses; it never issues a definitive legal or financial recommendation, and every answer is framed as informational, not advisory.
- **Out-of-scope handling** — questions about real accounts, real trades, or anything outside the five corpus categories are explicitly declined rather than answered speculatively.

## Success Metrics

Quality is measured, not asserted, via a committed evaluation harness (RAGAS over a golden set of 20+ questions):

- **Context precision / context recall** — the hybrid retrieval + reranking stage returns the clauses that actually answer the question, and doesn't miss them.
- **Faithfulness** — generated answers don't contradict or go beyond the retrieved context.
- **Answer relevancy** — generated answers actually address what was asked.
- **Abstention correctness** — questions genuinely outside the corpus produce an explicit abstention, not a fabricated answer (verified via a committed refusal example and failure-taxonomy analysis).
- **Reproducibility** — every metric above is re-derivable from a single committed command against committed sample data, not a one-time claim.
