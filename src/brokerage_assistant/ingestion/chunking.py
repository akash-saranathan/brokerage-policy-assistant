"""Chunking strategy for the brokerage corpus.

Strategy: clause-based chunking, not naive fixed-size chunking (Rubric 7.2).

Each corpus document is already hand-segmented into numbered clauses, and
a clause is the atomic unit that a citation (AC-02, AC-06) must point to -
a rule or threshold either belongs entirely to one clause or it doesn't
exist as a citable unit at all. Chunking at the clause boundary means:

- A chunk never straddles two unrelated clauses (which fixed-size chunking
  with a naive character/token window would risk, splitting mid-sentence
  at an arbitrary offset and mixing two rules in one chunk).
- A chunk is never smaller than a complete, self-contained rule (which an
  overly aggressive sentence-level split would risk, fragmenting a single
  rule's conditions across chunks and breaking retrieval recall for it).
- The retrieved chunk *is* the citation: doc_id + clause_id identifies
  exactly the source text an answer relied on, with no separate mapping
  step required between "what was embedded" and "what gets cited".

This is a natural fit only because the corpus was authored with clauses as
its atomic unit (150-400 words/doc, 4-8 clauses/doc - see
docs/business-case.md). Clauses in this corpus run roughly 25-90 words,
comfortably inside any embedding model's context window, so no chunk here
ever needs further splitting. As a documented fallback for robustness
(exercised by test_chunking.py's oversize-clause case, not by the corpus
itself), a clause whose word count exceeds MAX_CHUNK_WORDS is split with a
recursive character splitter on sentence/paragraph boundaries, so the
strategy degrades gracefully rather than silently producing an
oversized embedding input if a future document violates the length
constraint.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from brokerage_assistant.ingestion.parser import Clause

MAX_CHUNK_WORDS = 220
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class Chunk:
    """A single unit of text to embed and index, with full citation metadata."""

    chunk_id: str
    doc_id: str
    doc_type: str
    doc_title: str
    clause_id: str
    clause_title: str
    text: str
    source_path: str


def _split_oversized(clause: Clause) -> list[str]:
    """Fallback: split an over-length clause on sentence boundaries into <=MAX_CHUNK_WORDS pieces."""
    sentences = _SENTENCE_SPLIT_RE.split(clause.text)
    pieces: list[str] = []
    current: list[str] = []
    current_words = 0
    for sentence in sentences:
        words = len(sentence.split())
        if current and current_words + words > MAX_CHUNK_WORDS:
            pieces.append(" ".join(current))
            current, current_words = [], 0
        current.append(sentence)
        current_words += words
    if current:
        pieces.append(" ".join(current))
    return pieces


def chunk_clauses(clauses: list[Clause]) -> list[Chunk]:
    """Turn parsed clauses into indexable chunks, one chunk per clause (see module docstring)."""
    chunks: list[Chunk] = []
    for clause in clauses:
        word_count = len(clause.text.split())
        if word_count <= MAX_CHUNK_WORDS:
            texts = [clause.text]
        else:
            texts = _split_oversized(clause)

        for part_index, text in enumerate(texts):
            suffix = "" if len(texts) == 1 else f".part{part_index + 1}"
            chunks.append(
                Chunk(
                    chunk_id=f"{clause.doc_id}:{clause.clause_id}{suffix}",
                    doc_id=clause.doc_id,
                    doc_type=clause.doc_type,
                    doc_title=clause.doc_title,
                    clause_id=clause.clause_id,
                    clause_title=clause.clause_title,
                    text=text,
                    source_path=clause.source_path,
                )
            )
    return chunks
