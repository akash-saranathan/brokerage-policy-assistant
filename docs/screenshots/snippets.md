# UI Screenshots

Captured from the manual-testing chat UI (`make ui`), each a fresh conversation for a clean single-answer view.

## 1. Grounded answer — simple lookup

**Question:** *"What is the base initial margin requirement for benchmark index futures positions?"*

**File:** `grounded-answer.png`

Shows a single-clause question answered with the full structured output: the answer text, one real citation (`MFO-01/MFO-01.1`), the extracted `applicable_clause`, `threshold_or_timeline` ("12% of contract value"), and `required_action` — all pulled directly from the retrieved corpus clause, matching it word-for-word. Relevant because it demonstrates AC-02 (grounded answer with citation) and AC-06 (validated structured output) in the actual running system, not just in test assertions.

## 2. Abstention — out-of-scope question

**Question:** *"Can I trade international stocks like US equities through my Northbridge Securities account?"*

**File:** `abstention.png`

The corpus only covers domestic equity cash, F&O, and currency derivatives — nothing about international trading — so the system correctly refuses rather than guessing, shown as a distinct warning box with the standard information-only framing ("cannot provide legal or financial advice"). Relevant because it demonstrates AC-05 (abstention over fabrication) live, matching the same question already validated in the Phase 4 golden-set run (`eval/golden_set.json`, Q18).

## 3. Multi-part question — two citations, one answer

**Question:** *"What is the maximum validity period for a Good-Till-Date order, and what happens to a resting GTD order if the underlying security undergoes a corporate action before it fills?"*

**File:** `multi-part.png`

A single question with two distinct parts, answered completely with two separate citations (`RB-07/RB-07.2` for the 30-day validity rule, `RB-07/RB-07.4` for the corporate-action rule) rather than only addressing one half. Relevant because it demonstrates AC-07 (query transformation for multi-part questions) actually working end-to-end — both parts of the question were retrieved and answered, not just the first one a naive single-pass search would have found.
