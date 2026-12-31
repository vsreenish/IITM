"""runner.py — make one run: put every golden question through one configuration.

    record = run_pipeline(offline_config(), corpus_folder, golden_path, label="baseline")

The steps:

    Step 1  read the documents and the golden set
    Step 2  build the index (chunk, embed, store)
    Step 3  for every question: retrieve, generate, judge
    Step 4  write down exactly what was run (the manifest)
    Step 5  work out the KPIs, and save the run if a store was given

Everything is recorded: each answer, each retrieved chunk, each model call.
"""
from __future__ import annotations

import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.eval.golden import GoldenQuestion, golden_hash, load_golden
from src.eval.kpi import compute_kpis
from src.eval.metrics import evidence_found
from src.ingest.loaders import corpus_hash, load_corpus
from src.pipeline.calls import CallRecorder, FakeClock, RealClock
from src.pipeline.cost import PRICE_TABLE_VERSION
from src.rag.naive_rag import RagPipeline
from src.rag.types import Hit
from src.workbench.config import PipelineConfig
from src.workbench.menu import Method
from src.workbench.projects import relative
from src.workbench.records import QuestionResult, RetrievedItem, RunManifest, RunRecord


def run_pipeline(config: PipelineConfig, corpus_folder: str | Path, golden_path: str | Path,
                 label: str, store=None, project: str = "") -> RunRecord:
    """Make one run and return its record. With a `store` (a RunStore), the run is saved too."""
    # A run made of stand-ins only uses the simulated clock, so its latency
    # figures are the same every time. As soon as one real model is called, the
    # real clock is used: a real call takes real time, and that must be measured.
    # (A stand-in then really waits for its pretend delay.)
    uses_stand_ins = config.is_fake()
    clock_is_simulated = not config.uses_a_real_model()
    recorder = CallRecorder(FakeClock() if clock_is_simulated else RealClock())

    # Step 1: read the documents and the golden set.
    documents = load_corpus(corpus_folder)
    questions = load_golden(golden_path)

    # Step 2: build the index. Whatever this cost is the cost of indexing.
    pipeline = RagPipeline(documents, config, recorder)
    index_cost = sum(call.cost_usd for call in recorder.calls)

    # Step 3: put every question through the pipeline and mark the answer.
    judge, judge_settings = config.method_and_settings("judge")

    results: list[QuestionResult] = []
    for question in questions:
        recorder.question_id = question.id      # calls made from here on belong to this question
        result = answer_and_mark(question, pipeline, judge, judge_settings, recorder)
        results.append(result)
    recorder.question_id = None

    # Step 4: write down exactly what was run.
    models_used = sorted({call.model for call in recorder.calls})
    manifest = RunManifest(
        run_id=uuid.uuid4().hex[:10],
        label=label,
        project=project,
        created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        mode="fake" if uses_stand_ins else "live",
        clock="simulated" if clock_is_simulated else "real",
        config=config.written_out(),
        config_hash=config.hash(),
        corpus_dir=relative(corpus_folder),
        corpus_hash=corpus_hash(documents),
        n_docs=len(documents),
        golden_path=relative(golden_path),
        golden_hash=golden_hash(questions),
        n_questions=len(questions),
        models=models_used,
        price_table_version=PRICE_TABLE_VERSION,
        code_version=code_version(),
        index_stats=pipeline.index.stats,
        index_cost_usd=index_cost,
    )

    # Step 5: work out the KPIs, and save.
    record = RunRecord(
        manifest=manifest,
        kpis=compute_kpis(results),
        results=results,
        calls=recorder.calls,
    )
    if store is not None:
        store.save_run(record)
    return record


# ─── One question ───────────────────────────────────────────────────────────

def answer_and_mark(question: GoldenQuestion, pipeline: RagPipeline, judge: Method,
                    judge_settings, recorder: CallRecorder) -> QuestionResult:
    """Retrieve, generate and judge one question, timing each part."""
    calls_before = len(recorder.calls)

    # Retrieve.
    time_started = recorder.clock.now()
    hits = pipeline.retrieve(question.question, recorder)
    time_retrieved = recorder.clock.now()

    # Generate. A failure is written down, never hidden: the question counts as not successful.
    generation = None
    error = None
    try:
        generation = pipeline.generate(question.question, hits, recorder)
    except Exception as failure:
        error = f"{type(failure).__name__}: {failure}"
    time_generated = recorder.clock.now()

    # Judge. The judge's time is not counted in the latency: the user never waits for it.
    # A judge that fails is written down too: the question counts as not successful.
    score = None
    if generation is not None:
        try:
            score = judge.function(question, generation, hits, judge_settings, recorder)
        except Exception as failure:
            error = f"judge: {type(failure).__name__}: {failure}"

    calls_for_this_question = recorder.calls[calls_before:]

    # Did the search find the evidence? Only asked of questions that should be answered.
    evidence = {}
    if question.expected_behaviour == "answer":
        evidence = evidence_found(hits, question.expected_sources)

    retrieve_ms = round((time_retrieved - time_started) * 1000, 3)
    generate_ms = round((time_generated - time_retrieved) * 1000, 3)
    total_ms = round((time_generated - time_started) * 1000, 3)

    return QuestionResult(
        question_id=question.id,
        question=question.question,
        expected_behaviour=question.expected_behaviour,
        answer=generation.content if generation else "",
        abstained=generation.abstained if generation else False,
        sources=generation.sources if generation else [],
        confidence=generation.confidence if generation else 0.0,
        retrieved=[as_retrieved_item(hit) for hit in hits],
        judge=score,
        correct=bool(score and score.correct),
        cost_usd=sum(call.cost_usd for call in calls_for_this_question),
        cost_judge_usd=sum(call.cost_usd for call in calls_for_this_question
                           if call.stage == "judge"),
        latency_ms=total_ms,
        stage_latency_ms={"retrieve": retrieve_ms, "generate": generate_ms},
        retries=sum(call.retries for call in calls_for_this_question),
        error=error,
        **evidence,     # hit_doc, hit_section, section_recall, reciprocal_rank
    )


def as_retrieved_item(hit: Hit) -> RetrievedItem:
    return RetrievedItem(
        chunk_id=hit.chunk.chunk_id,
        doc_id=hit.chunk.doc_id,
        section_ids=hit.chunk.section_ids,
        score=hit.score,
        rank=hit.rank,
        text=hit.chunk.text,
    )


# ─── Which version of the code made the run ─────────────────────────────────

def code_version() -> dict:
    """The git commit, and whether there were uncommitted changes. Empty if git is not there."""
    this_folder = Path(__file__).resolve().parent

    def git(*arguments: str) -> str:
        finished = subprocess.run(["git", *arguments], cwd=this_folder, capture_output=True,
                                  text=True, timeout=10, check=True)
        return finished.stdout.strip()

    try:
        commit = git("rev-parse", "--short", "HEAD")
        uncommitted_changes = git("status", "--porcelain")
        return {"commit": commit, "dirty": bool(uncommitted_changes)}
    except Exception:
        return {}
