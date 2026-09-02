"""Helpers for parsing JSON out of an LLM's raw text response.

Shared by query transformation (Phase 2) and generation (Phase 3) - both
prompt Gemini for a strict JSON response and need the same defensive
unwrapping, since models sometimes wrap JSON in a ```json ... ``` fence
despite being told not to.
"""

from __future__ import annotations


def strip_code_fence(text: str) -> str:
    """Strip a ```json ... ``` (or bare ```...```) wrapper around a JSON response, if present."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        if text.endswith("```"):
            text = text[:-3]
        if text.lower().startswith("json"):
            text = text[4:]
    return text.strip()
