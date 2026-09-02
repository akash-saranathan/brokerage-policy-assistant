"""CLI entry point: brokerage_assistant ingest / query / eval."""

from __future__ import annotations

import typer

from brokerage_assistant.generation.generate import generate_answer
from brokerage_assistant.ingestion.ingest import run_ingestion
from brokerage_assistant.retrieval.pipeline import RetrievalPipeline

app = typer.Typer(help="Brokerage Rules & Trading Policy Assistant CLI")


@app.command()
def ingest() -> None:
    """Run the ingestion pipeline: chunk, embed, and persist the corpus (AC-01)."""
    count = run_ingestion()
    typer.echo(f"Ingested corpus: {count} vectors in persisted store.")


@app.command()
def query(question: str) -> None:
    """Ask a question against the assistant (AC-02, AC-05, AC-06)."""
    pipeline = RetrievalPipeline.build()
    answer = generate_answer(question, pipeline)

    if answer.abstained:
        typer.echo(f"[ABSTAINED] {answer.answer}")
        return

    typer.echo(answer.answer)
    typer.echo("\nCitations:")
    for citation in answer.citations:
        typer.echo(f"  - {citation.doc_id} / {citation.clause_id} "
                    f"({citation.doc_title} - {citation.clause_title})")
    if answer.applicable_clause:
        typer.echo(f"\nApplicable clause: {answer.applicable_clause}")
    if answer.threshold_or_timeline:
        typer.echo(f"Threshold/timeline: {answer.threshold_or_timeline}")
    if answer.required_action:
        typer.echo(f"Required action: {answer.required_action}")
    typer.echo(f"Confidence: {answer.confidence}")


if __name__ == "__main__":
    app()
