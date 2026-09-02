"""Thin wrapper around the Gemini chat model via LangChain.

One client construction path shared by query transformation, generation,
and evaluation, so model/timeout handling stays consistent across all
three. Reads GOOGLE_API_KEY from the environment (see .env.example).
"""

from __future__ import annotations

from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI


@lru_cache(maxsize=None)
def _get_chat_model(model_name: str, timeout_seconds: float) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model=model_name, timeout=timeout_seconds)


def generate_text(prompt: str, model_name: str, timeout_seconds: float) -> str:
    """Make a single Gemini call and return the raw text response."""
    model = _get_chat_model(model_name, timeout_seconds)
    response = model.invoke(prompt)
    return str(response.content)
