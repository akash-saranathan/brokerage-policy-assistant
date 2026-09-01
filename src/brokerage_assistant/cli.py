"""CLI entry point: brokerage_assistant ingest / query / eval."""

from __future__ import annotations

import typer

from brokerage_assistant.ingestion.ingest import run_ingestion

app = typer.Typer(help="Brokerage Rules & Trading Policy Assistant CLI")


@app.command()
def ingest() -> None:
    """Run the ingestion pipeline: chunk, embed, and persist the corpus (AC-01)."""
    count = run_ingestion()
    typer.echo(f"Ingested corpus: {count} vectors in persisted store.")


@app.command()
def query(question: str) -> None:
    """Ask a question against the assistant (built in Phase 3 - Grounded Generation)."""
    typer.echo("query is not implemented yet - built in Phase 3 (Grounded Generation).")


if __name__ == "__main__":
    app()
