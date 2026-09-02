"""Brokerage Rules & Trading Policy Assistant - RAG engineering capstone (AAIE_007_CAP)."""

from dotenv import load_dotenv

from brokerage_assistant.logging_config import configure_logging

# Load .env and set up logging once, here, so every entry point (CLI,
# Streamlit app, ad-hoc scripts) gets both without having to call this itself.
load_dotenv()
configure_logging()

__version__ = "0.1.0"
