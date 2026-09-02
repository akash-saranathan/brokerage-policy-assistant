# Committed Sample: Grounded Answer with Citations

Demonstrates AC-02 (grounded answer with ≥1 clause-level citation), AC-06 (validated structured output), and the guardrail policy's citation-required rule (`docs/guardrail-policy.md`, Section 1). Companion to `eval/samples/abstention_example.md`.

**How this was produced:** run for real via `generate_answer()` against the fully-populated, real persisted Chroma store, using a live Gemini call (`gemini-3.6-flash`) — not mocked, not hand-authored. This is the sample that was intentionally left uncommitted in Phase 3 pending a working `GOOGLE_API_KEY`.

## Query

> What are the settlement timelines for equity delivery, and when do I get my funds paid out?

## Structured Output (`GroundedAnswer`, real output)

```json
{
  "answer": "According to the policy, equity delivery trades are settled on a T+1 basis, meaning securities and funds for trades executed on day T are exchanged and finalized by the end of day T+1. For funds payout resulting from a net sell obligation, funds are paid out to the client's registered bank account within 1 trading day of settlement (T+2 from the trade date). In cases where payout arises from an account closure, the remaining credit balance is paid out within 5 trading days of the closure request acceptance.",
  "citations": [
    {
      "doc_id": "SET-01",
      "clause_id": "SET-01.1",
      "doc_title": "Equity Delivery Settlement Cycle (T+1)",
      "clause_title": "Settlement Cycle"
    },
    {
      "doc_id": "SET-04",
      "clause_id": "SET-04.1",
      "doc_title": "Funds Pay-Out Timelines to Clients",
      "clause_title": "Standard Payout Timeline"
    },
    {
      "doc_id": "SET-04",
      "clause_id": "SET-04.5",
      "doc_title": "Funds Pay-Out Timelines to Clients",
      "clause_title": "Account Closure Payout"
    },
    {
      "doc_id": "ACT-07",
      "clause_id": "ACT-07.2",
      "doc_title": "Account Closure and Fund Withdrawal Terms",
      "clause_title": "Final Balance Payout"
    }
  ],
  "applicable_clause": "SET-01.1, SET-04.1",
  "threshold_or_timeline": "T+1 settlement cycle for equity trades; payout within 1 trading day of settlement (T+2 from trade date); 5 trading days for account closure payout",
  "required_action": null,
  "confidence": "high",
  "abstained": false
}
```

## Notable

All four citations resolve to real corpus clauses; none were dropped by the hallucination guard in `generate.py::_parse_llm_response()`. `SET-04.5` and its cross-reference from `ACT-07.2` are the exact clauses added during the corpus cross-document consistency pass (see `docs/imply_doc.md`, Phase 1) to fix a previously-mismatched reference — this answer demonstrates that fix is actually reachable and used in a real generated response, not just present in the corpus.
