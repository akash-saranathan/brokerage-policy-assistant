"""Local, no-LLM query transformation: decomposition + acronym expansion (AC-07).

Deliberately implemented without an LLM call: doing this via Gemini would
add cost, latency, and an external-API dependency to *every* retrieval
call, for a domain narrow and well-defined enough that a lightweight
heuristic - splitting multi-part questions on conjunctions, and expanding
known domain acronyms so a query using "F&O" still matches a clause that
spells out "futures and options" - already satisfies what AC-07 asks for.
Gemini is reserved for generation and evaluation (Phases 3-4).
"""

from __future__ import annotations

import re

_SPLIT_RE = re.compile(r"\s+(?:and also|as well as|and)\s+|\s*;\s*", re.IGNORECASE)

_ACRONYMS = {
    "f&o": "futures and options",
    "fno": "futures and options",
    "stt": "securities transaction tax",
    "dp": "depository participant",
    "kyc": "know your customer",
    "poa": "power of attorney",
    "mtm": "mark to market",
    "gtd": "good till date",
    "ioc": "immediate or cancel",
    "span": "standard portfolio analysis of risk",
    "amo": "after market order",
    "t+1": "trade date plus one trading day",
}

_ACRONYM_RE = re.compile(
    r"\b(" + "|".join(re.escape(a) for a in sorted(_ACRONYMS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def expand_acronyms(query: str) -> str:
    """Append the expanded form of any known domain acronym found in the query."""
    found = {_ACRONYMS[m.group(1).lower()] for m in _ACRONYM_RE.finditer(query)}
    if not found:
        return query
    return f"{query} ({'; '.join(sorted(found))})"


def decompose(query: str) -> list[str]:
    """Split a multi-part question into independently retrievable sub-questions."""
    parts = [p.strip() for p in _SPLIT_RE.split(query) if p.strip()]
    return parts if len(parts) > 1 else [query]


def transform_query(query: str) -> list[str]:
    """Full query transformation: decompose into sub-questions, then expand each (AC-07)."""
    return [expand_acronyms(part) for part in decompose(query)]
