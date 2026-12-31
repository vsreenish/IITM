"""records.py — what one run writes down.

    RunRecord
    ├── manifest    what was run: the configuration, the documents, the golden set, when
    ├── kpis        the numbers for the run as a whole
    ├── results     one QuestionResult per golden question
    └── calls       every model call that was made

A record is evidence. Once saved it is never changed (see runstore.py).
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from src.pipeline.calls import ModelCall
from src.rag.types import JudgeScore


class RetrievedItem(BaseModel):
    """One chunk that the search returned for a question."""
    chunk_id: str
    doc_id: str
    section_ids: list[str]
    score: float
    rank: int
    text: str


class QuestionResult(BaseModel):
    """What happened to one golden question."""
    question_id: str
    question: str
    expected_behaviour: str

    # What the pipeline did
    answer: str
    abstained: bool
    sources: list[str]
    confidence: float
    retrieved: list[RetrievedItem]

    # Did the search find the evidence? (None for a question that should not be answered)
    hit_doc: bool | None = None
    hit_section: bool | None = None
    section_recall: float | None = None
    reciprocal_rank: float | None = None

    # How the answer was marked
    judge: JudgeScore | None = None
    correct: bool

    # What it cost and how long it took
    cost_usd: float                 # question embedding + answer + judge
    cost_judge_usd: float
    latency_ms: float               # retrieve + generate, as the user would experience it
    stage_latency_ms: dict[str, float]
    retries: int
    error: str | None = None


class RunManifest(BaseModel):
    """Everything needed to know exactly what a run measured."""
    run_id: str
    label: str
    project: str = ""
    created_at: str
    mode: str                       # "fake" if any stage used a stand-in, otherwise "live"
    clock: str                      # "simulated" or "real"
    config: dict                    # the configuration, every default written out
    config_hash: str
    corpus_dir: str
    corpus_hash: str
    n_docs: int
    golden_path: str
    golden_hash: str
    n_questions: int
    models: list[str]
    price_table_version: str
    code_version: dict = Field(default_factory=dict)
    index_stats: dict = Field(default_factory=dict)    # chunks; embeddings reused and built
    index_cost_usd: float = 0.0     # what building the index cost in this run: reused work is free


class RunRecord(BaseModel):
    manifest: RunManifest
    kpis: dict
    results: list[QuestionResult]
    calls: list[ModelCall]
