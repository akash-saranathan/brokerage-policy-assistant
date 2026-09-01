# Guardrail Policy

This document is the policy the assistant's generation stage must implement (runtime enforcement — the guardrail prompt and abstention logic — is built in Phase 3, `src/brokerage_assistant/generation/`). It exists as a standalone, auditable policy statement, separate from the prompt text itself.

## 1. Citation-Required

Every answer the assistant returns must carry at least one clause-level citation — a specific `doc_id` and clause id (e.g. `RB-01.3`) from the corpus — that the answer's content is drawn from. An answer with no supporting citation is not a valid answer; it must instead fall through to the abstention path (Section 2).

Citations identify the document and clause, not just the document, so a reviewer can verify the exact source text an answer relied on.

## 2. Abstention Behavior

When retrieved context does not contain enough information to answer a question with confidence, the assistant must:

- Say explicitly that the corpus does not support an answer, rather than generating a plausible-sounding guess.
- Report a low-confidence / no-grounding indicator on the structured response rather than omitting it.
- Never blend a partially-supported answer with fabricated detail to fill a gap — a partial answer must be scoped to only what the retrieved context actually supports, with the unsupported part flagged as unanswered.

Abstention is the default when in doubt: a wrong "I don't know" costs less than a wrong confident answer in this domain.

## 3. Information-Only, No Advice

The assistant surfaces applicable rules, policy clauses, thresholds, and required actions from the corpus. It does not:

- Issue a definitive legal or financial recommendation ("you should...", "the correct course of action is...").
- Present its output as a substitute for advice from a licensed professional or compliance officer.
- Make a decision on behalf of the user (e.g. approving a trade, waiving a fee).

Every answer is framed as "the policy states X," not "you should do X."

## 4. Out-of-Scope Handling

The assistant only answers questions within the five corpus categories (rulebook, margin/F&O policy, settlement & payout, account & trading terms, fees & brokerage schedule). For anything else — real account or trade specifics, questions about other brokerages, general market commentary, or topics with no corpus coverage — it declines explicitly rather than attempting a speculative answer, and states that the question is out of scope for this assistant.

## Verification

This policy is exercised, not just declared: Phase 3 commits a sample grounded answer (demonstrating Section 1) and a sample abstention/refusal response (demonstrating Section 2) under `eval/samples/`, and the golden evaluation set (`eval/golden_set.json`, Phase 4) includes questions specifically designed to trigger abstention, so the failure-taxonomy analysis can confirm the policy holds in practice.
