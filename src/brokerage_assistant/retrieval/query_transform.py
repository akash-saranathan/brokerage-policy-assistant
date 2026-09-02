"""Query transformation via Gemini, with a local rule-based fallback (AC-07).

Primary path: a single Gemini call per incoming query performs genuine
semantic rewrite/expansion/decomposition - splitting multi-part questions,
expanding domain acronyms, and resolving ambiguity using the model's
understanding of the question, not just conjunction-splitting.

Fallback path (NFR-05): if the Gemini call fails or times out after
retries, transformation falls back to local, rule-based decomposition
(splitting on "and"/"as well as"/";") and a fixed acronym dictionary. This
keeps retrieval working even when Gemini is unavailable, at the cost of
not handling ambiguity the rule-based path can't recognize.
"""

from __future__ import annotations

import json
import logging
import re
import time

from brokerage_assistant.config.loader import QueryTransformConfig
from brokerage_assistant.llm.gemini_client import generate_text
from brokerage_assistant.llm.json_utils import strip_code_fence
from brokerage_assistant.llm.retry import GeminiCallFailed, call_with_retry

logger = logging.getLogger("brokerage_assistant.retrieval.query_transform")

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

_LLM_PROMPT_TEMPLATE = """You are a query rewriting assistant for a brokerage rules and trading \
policy retrieval system. The corpus covers five categories: exchange rulebook (order types, \
trading sessions, circuit breakers), margin & F&O policy, settlement & payout procedures, \
account-opening & trading terms, and fees & brokerage schedule.

Given a user's question, rewrite it into one or more self-contained, unambiguous search queries \
optimized for retrieval:
- If the question has multiple distinct parts, split it into separate queries, one per part.
- Expand abbreviations or domain jargon into their full form (e.g. "F&O" -> "futures and options", \
"STT" -> "securities transaction tax").
- If the question is ambiguous or a vague reference could plausibly relate to more than one of the \
five categories above, produce one rewritten query per plausible reading, so retrieval can search \
each.
- Do not answer the question. Only rewrite it.

Return ONLY a JSON array of strings, with no other text. Example: ["query one", "query two"]

User question: {query}"""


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


def transform_query_via_llm(query: str, model_name: str, timeout_seconds: float) -> list[str]:
    """Single Gemini call: rewrite/expand/decompose the query. Raises on any failure
    (network, timeout, or a response that isn't a valid JSON array of strings)."""
    raw = generate_text(_LLM_PROMPT_TEMPLATE.format(query=query), model_name, timeout_seconds)
    parsed = json.loads(strip_code_fence(raw))
    if not isinstance(parsed, list) or not all(isinstance(item, str) for item in parsed):
        raise ValueError("Gemini query-transform response was not a JSON array of strings")
    cleaned = [item.strip() for item in parsed if item.strip()]
    if not cleaned:
        raise ValueError("Gemini query-transform response contained no usable queries")
    return cleaned


def transform_query_fallback(query: str) -> list[str]:
    """Local, no-LLM transformation: conjunction-split decomposition + acronym expansion."""
    return [expand_acronyms(part) for part in decompose(query)]


def transform_query(query: str, config: QueryTransformConfig) -> list[str]:
    """Transform a query for retrieval (AC-07): Gemini first, local fallback on failure (NFR-05)."""
    start = time.perf_counter()
    try:
        result = call_with_retry(
            lambda: transform_query_via_llm(query, config.model_name, config.timeout_seconds),
            max_retries=config.max_retries,
            backoff_seconds=config.backoff_seconds,
        )
        logger.info("query-transform call completed in %.0fms", (time.perf_counter() - start) * 1000)
        return result
    except GeminiCallFailed:
        logger.info(
            "query-transform call failed after %.0fms, using local fallback",
            (time.perf_counter() - start) * 1000,
        )
        return transform_query_fallback(query)
