"""Parse corpus markdown files into structured clause records.

Each corpus document is YAML front-matter (doc_id, doc_type, title) followed
by one or more "## Clause <ID> — <title>" sections. This is the structural
unit that chunking.py builds chunks from (AC-01).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

_CLAUSE_HEADER_RE = re.compile(r"^##\s+Clause\s+(?P<clause_id>\S+)\s*(?:—|-)?\s*(?P<clause_title>.*)$")
_FRONT_MATTER_RE = re.compile(r"^---\n(?P<meta>.*?)\n---\n(?P<body>.*)$", re.DOTALL)


@dataclass(frozen=True)
class Clause:
    """A single numbered clause parsed from a corpus document."""

    doc_id: str
    doc_type: str
    doc_title: str
    clause_id: str
    clause_title: str
    text: str
    source_path: str


def parse_document(path: Path) -> list[Clause]:
    """Parse one corpus markdown file into its constituent clauses."""
    raw = path.read_text(encoding="utf-8")
    match = _FRONT_MATTER_RE.match(raw)
    if not match:
        raise ValueError(f"{path}: missing YAML front-matter (expected '---' delimited block)")

    meta = yaml.safe_load(match.group("meta"))
    doc_id = meta["doc_id"]
    doc_type = meta["doc_type"]
    doc_title = meta["title"]
    body = match.group("body")

    lines = body.splitlines()
    clauses: list[Clause] = []
    current_id: str | None = None
    current_title = ""
    current_lines: list[str] = []

    def _flush() -> None:
        if current_id is not None:
            text = "\n".join(current_lines).strip()
            if text:
                clauses.append(
                    Clause(
                        doc_id=doc_id,
                        doc_type=doc_type,
                        doc_title=doc_title,
                        clause_id=current_id,
                        clause_title=current_title,
                        text=text,
                        source_path=str(path),
                    )
                )

    for line in lines:
        header = _CLAUSE_HEADER_RE.match(line)
        if header:
            _flush()
            current_id = header.group("clause_id")
            current_title = header.group("clause_title").strip()
            current_lines = []
        elif current_id is not None:
            current_lines.append(line)
    _flush()

    if not clauses:
        raise ValueError(f"{path}: no '## Clause <ID>' sections found")
    return clauses


def parse_corpus(corpus_dir: Path) -> list[Clause]:
    """Parse every markdown document under corpus_dir into a flat list of clauses."""
    clauses: list[Clause] = []
    for path in sorted(corpus_dir.rglob("*.md")):
        clauses.extend(parse_document(path))
    return clauses
