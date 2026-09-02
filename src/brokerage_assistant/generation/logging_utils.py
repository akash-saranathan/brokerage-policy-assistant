"""Query/answer logging with PII masking (NFR-08: basic logging; NFR-03: no
plaintext PII in logs, even though the corpus and expected queries are synthetic)."""

from __future__ import annotations

import logging
import re

from brokerage_assistant.schemas.answer import GroundedAnswer

logger = logging.getLogger("brokerage_assistant.generation")

_PII_PATTERNS = [
    re.compile(r"[A-Z]{5}[0-9]{4}[A-Z]"),  # PAN-like identifiers
    re.compile(r"\b\d{9,}\b"),  # long numeric sequences (account/phone numbers)
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),  # email addresses
]


def mask_pii(text: str) -> str:
    """Replace anything that looks like a PII pattern with a redaction marker."""
    masked = text
    for pattern in _PII_PATTERNS:
        masked = pattern.sub("[REDACTED]", masked)
    return masked


def log_query_and_answer(query: str, answer: GroundedAnswer) -> None:
    """Log one query/answer pair. Never logs raw citation text or the query verbatim -
    only the masked query and answer metadata (NFR-08 provenance without leaking PII)."""
    logger.info(
        "query=%r abstained=%s confidence=%s citation_count=%d",
        mask_pii(query),
        answer.abstained,
        answer.confidence,
        len(answer.citations),
    )
