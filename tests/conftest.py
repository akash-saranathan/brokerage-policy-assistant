"""Pytest session setup: load .env so GOOGLE_API_KEY (and any other secrets)
are available to tests that make a live Gemini call, without requiring the
shell environment to have them pre-exported."""

from __future__ import annotations

from dotenv import load_dotenv

load_dotenv()
