"""Re-runnable RAGAS evaluation harness (AC-08, AC-09, AC-10, NFR-05, NFR-06).

Scores one system-under-test model at a time against eval/golden_set.json,
computing RAGAS context precision, context recall, faithfulness, and answer
relevancy for each question. Both the generation model and the judge model
are explicit CLI arguments (see AC-10 in specs/acceptance-criteria.md - the
brief only requires the judge to be a Gemini model, not one shared judge
across comparison runs), so a two-model comparison can use a cross-judge
setup (each model judged by the other) to spread RAGAS's judge-call load
across two separate free-tier quota pools instead of one.

Resumable (NFR-05): results are written to the output file one question at a
time as they complete, keyed by golden-set id. Re-running the same command
skips ids already present in that file, so a crash or a rate-limit failure
partway through loses at most the one in-flight question, not the whole run.
The output filename encodes both the generation and judge model, so a run
under a different judge never collides with, or gets confused for, a
previous run's results.

Cross-run query-transform cache: transform_query()'s output depends only on
the question text, not on which model is under test, so it would otherwise
be recomputed identically by every comparison run scored against the same
golden set. Results are cached to disk (eval/reports/raw/
query_transform_cache.json) keyed by question text and reused by any later
run, saving one redundant Gemini call per already-seen question.

Usage:
    python -m eval.run_eval --model gemini-3.5-flash-lite --judge gemini-3.1-flash-lite --limit 10
    python -m eval.run_eval --model gemini-3.1-flash-lite --judge gemini-3.5-flash-lite

--limit N scores only the first N questions from the golden set (in file
order). Combined with resumability, running the same command again with a
higher --limit continues from where the previous invocation stopped.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from ragas import EvaluationDataset, SingleTurnSample, evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import answer_relevancy, context_precision, context_recall, faithfulness
from ragas.run_config import RunConfig

from brokerage_assistant.config.loader import AppConfig, load_config
from brokerage_assistant.generation.generate import generate_answer
from brokerage_assistant.retrieval.pipeline import RetrievalPipeline
from brokerage_assistant.retrieval.query_transform import transform_query

logger = logging.getLogger("eval.run_eval")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
GOLDEN_SET_PATH = PROJECT_ROOT / "eval" / "golden_set.json"
REPORTS_RAW_DIR = PROJECT_ROOT / "eval" / "reports" / "raw"
QUERY_TRANSFORM_CACHE_PATH = REPORTS_RAW_DIR / "query_transform_cache.json"

# Sequential (max_workers=1): deliberate pacing against free-tier Gemini rate
# limits (NFR-05), not parallel throughput. Generous retries/backoff so a
# transient 429/5xx during a long run doesn't fail the question outright.
_JUDGE_RUN_CONFIG = RunConfig(timeout=180, max_retries=6, max_wait=60, max_workers=1)

_METRICS = [context_precision, context_recall, faithfulness, answer_relevancy]

_call_counter = {"count": 0}


def _install_call_counter() -> None:
    """Patch ChatGoogleGenerativeAI to count every actual model request
    (including retries), across both our own calls and RAGAS's internal judge
    calls, so the per-question call counts reported during a run are measured
    directly rather than estimated."""
    from langchain_google_genai import chat_models as cgm

    if getattr(cgm.ChatGoogleGenerativeAI, "_eval_call_counter_installed", False):
        return

    orig_generate = cgm.ChatGoogleGenerativeAI._generate
    orig_agenerate = cgm.ChatGoogleGenerativeAI._agenerate

    def counted_generate(self, *args, **kwargs):
        _call_counter["count"] += 1
        return orig_generate(self, *args, **kwargs)

    async def counted_agenerate(self, *args, **kwargs):
        _call_counter["count"] += 1
        return await orig_agenerate(self, *args, **kwargs)

    cgm.ChatGoogleGenerativeAI._generate = counted_generate
    cgm.ChatGoogleGenerativeAI._agenerate = counted_agenerate
    cgm.ChatGoogleGenerativeAI._eval_call_counter_installed = True


def call_count() -> int:
    return _call_counter["count"]


def _slug(model_name: str) -> str:
    return model_name.replace("/", "_").replace(":", "_")


def _load_golden_set(limit: int | None) -> list[dict]:
    entries = json.loads(GOLDEN_SET_PATH.read_text(encoding="utf-8"))
    return entries[:limit] if limit is not None else entries


def _load_existing_results(path: Path) -> dict[str, dict]:
    """Load previously completed results for resumability (NFR-05)."""
    if not path.exists():
        return {}
    results: dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        results[record["id"]] = record
    return results


def _append_result(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def _load_transform_cache() -> dict[str, list[str]]:
    if not QUERY_TRANSFORM_CACHE_PATH.exists():
        return {}
    return json.loads(QUERY_TRANSFORM_CACHE_PATH.read_text(encoding="utf-8"))


def _save_transform_cache(cache: dict[str, list[str]]) -> None:
    QUERY_TRANSFORM_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    QUERY_TRANSFORM_CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")


def _score_one(
    question: str, response: str, retrieved_contexts: list[str], reference: str, ragas_llm, ragas_embeddings
) -> dict[str, float]:
    """Run all 4 RAGAS metrics for a single question via a 1-row EvaluationDataset."""
    sample = SingleTurnSample(
        user_input=question,
        response=response,
        retrieved_contexts=retrieved_contexts or [""],
        reference=reference,
    )
    dataset = EvaluationDataset(samples=[sample])
    result = evaluate(
        dataset,
        metrics=_METRICS,
        llm=ragas_llm,
        embeddings=ragas_embeddings,
        run_config=_JUDGE_RUN_CONFIG,
        show_progress=False,
        raise_exceptions=False,
    )
    row = result.to_pandas().iloc[0]
    return {
        "context_precision": float(row["context_precision"]),
        "context_recall": float(row["context_recall"]),
        "faithfulness": float(row["faithfulness"]),
        "answer_relevancy": float(row["answer_relevancy"]),
    }


def run(
    model_name: str,
    judge_model: str,
    limit: int | None,
    pace_seconds: float,
    output_path: Path | None,
) -> Path:
    _install_call_counter()

    config: AppConfig = load_config()
    eval_config = config.model_copy(
        update={"generation": config.generation.model_copy(update={"model_name": model_name})}
    )

    logger.info("system-under-test model: %s | judge model: %s", model_name, judge_model)

    ragas_llm = LangchainLLMWrapper(ChatGoogleGenerativeAI(model=judge_model))
    ragas_embeddings = LangchainEmbeddingsWrapper(
        HuggingFaceEmbeddings(model_name=config.embedding.model_name)
    )

    pipeline = RetrievalPipeline.build(config)
    golden_set = _load_golden_set(limit)
    transform_cache = _load_transform_cache()

    output_path = output_path or REPORTS_RAW_DIR / f"{_slug(model_name)}__judge_{_slug(judge_model)}.jsonl"
    existing = _load_existing_results(output_path)
    logger.info(
        "golden set: %d question(s) selected, %d already completed in %s",
        len(golden_set),
        sum(1 for e in golden_set if e["id"] in existing),
        output_path,
    )

    for i, entry in enumerate(golden_set):
        if entry["id"] in existing:
            logger.info("[%s] already scored, skipping", entry["id"])
            continue

        count_before = call_count()

        question = entry["question"]
        if question in transform_cache:
            sub_queries = transform_cache[question]
            logger.info("[%s] query-transform cache hit", entry["id"])
        else:
            sub_queries = transform_query(question, config.query_transform)
            transform_cache[question] = sub_queries
            _save_transform_cache(transform_cache)

        logger.info("[%s] retrieving + generating (%s)", entry["id"], question)
        scored = pipeline.retrieve_with_scores(question, sub_queries=sub_queries)
        answer = generate_answer(question, pipeline, config=eval_config, retrieved=scored)

        retrieved_contexts = [f"[{c.doc_id}/{c.clause_id}] {c.text}" for c, _ in scored]
        retrieved_chunk_refs = [{"doc_id": c.doc_id, "clause_id": c.clause_id} for c, _ in scored]

        logger.info("[%s] scoring with RAGAS (judge=%s)", entry["id"], judge_model)
        ragas_scores = _score_one(
            question, answer.answer, retrieved_contexts, entry["reference"], ragas_llm, ragas_embeddings
        )

        record = {
            "id": entry["id"],
            "category": entry["category"],
            "query_type": entry["query_type"],
            "question": question,
            "reference": entry["reference"],
            "expect_abstain": entry["expect_abstain"],
            "model": model_name,
            "judge_model": judge_model,
            "generated_answer": answer.model_dump(),
            "retrieved_contexts": retrieved_contexts,
            "retrieved_chunk_refs": retrieved_chunk_refs,
            "ragas_scores": ragas_scores,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        _append_result(output_path, record)

        calls_this_question = call_count() - count_before
        logger.info(
            "[%s] done: abstained=%s scores=%s | calls this question=%d | running total=%d",
            entry["id"],
            answer.abstained,
            ragas_scores,
            calls_this_question,
            call_count(),
        )

        if pace_seconds and i < len(golden_set) - 1:
            time.sleep(pace_seconds)

    return output_path


def _default_judge_model() -> str:
    return os.environ.get("GEMINI_JUDGE_MODEL", "gemini-3.5-flash-lite")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model", required=True, help="System-under-test Gemini model name (e.g. gemini-3.5-flash-lite)"
    )
    parser.add_argument(
        "--judge",
        default=None,
        help="Judge model for RAGAS scoring (defaults to GEMINI_JUDGE_MODEL env var)",
    )
    parser.add_argument("--limit", type=int, default=None, help="Only score the first N golden-set questions")
    parser.add_argument(
        "--pace-seconds", type=float, default=2.0, help="Delay between questions to pace Gemini calls (NFR-05)"
    )
    parser.add_argument("--output", type=Path, default=None, help="Override the results output path")
    args = parser.parse_args()

    judge_model = args.judge or _default_judge_model()
    output_path = run(args.model, judge_model, args.limit, args.pace_seconds, args.output)
    print(f"Results written to {output_path}")


if __name__ == "__main__":
    main()
