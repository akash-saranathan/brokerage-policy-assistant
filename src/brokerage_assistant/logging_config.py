"""Central logging configuration (NFR-08: basic logging of queries and answers).

Writes to logs/app.log (rotating) so every step logged anywhere under the
'brokerage_assistant' logger namespace ends up in one file, without each
module configuring its own handler. Called once from __init__.py so every
entry point (CLI, Streamlit app, tests) gets it for free.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "app.log"

_configured = False


def configure_logging() -> None:
    """Idempotent - safe to call from every entry point without double-configuring."""
    global _configured
    if _configured:
        return
    _configured = True

    LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s %(name)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    logger = logging.getLogger("brokerage_assistant")
    logger.setLevel(logging.INFO)
    logger.addHandler(file_handler)
    logger.propagate = False
