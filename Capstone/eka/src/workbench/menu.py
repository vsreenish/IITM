"""menu.py — every stage of the pipeline, and the ways of doing each one.

A question passes through six stages. Each stage can be done in more than one
way; each way is a "method": one function, with one settings class.

    chunk      cut the documents into pieces
    embed      turn text into vectors
    store      keep the vectors and find the closest
    retrieve   find the chunks for a question
    generate   write the answer
    judge      mark the answer

To add a new way of doing a stage:

    1. Write its function and its settings class in the stage's own file.
    2. Add one line to ALL_METHODS below.
    3. Explain it in docs/help/ (one entry for the method, one for each setting).

The screens then offer it, and the contract tests check it, with no other
change. A test fails until the help entries exist.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from src.eval.judge import RubricSettings, judge_rubric
from src.pipeline.llm import KEY_NAME
from src.rag.chunker import FixedSettings, SentenceSettings, chunk_fixed, chunk_sentence
from src.rag.embeddings import embed_openai_small
from src.rag.generate import GroundedSettings, generate_grounded
from src.rag.retriever import DenseSettings, retrieve_dense
from src.rag.store import memory_store
from src.rag.types import NoSettings, Settings
from src.workbench.fakes import (
    FakeEmbedSettings,
    FakeGenerateSettings,
    FakeJudgeSettings,
    embed_fake,
    generate_fake,
    judge_fake,
)

STAGES = ("chunk", "embed", "store", "retrieve", "generate", "judge")

# The three stages that call a model. Each has an offline stand-in (fakes.py).
MODEL_STAGES = ("embed", "generate", "judge")


@dataclass(frozen=True)
class Method:
    stage: str
    name: str
    function: Callable
    settings_class: type[Settings]
    fake: bool = False          # True for an offline stand-in
    needs_key: str = ""         # the .env entry a hosted model needs, e.g. "OPENAI_API_KEY".
                                # A method with a "model" setting takes the key from models.yaml.

    @property
    def key(self) -> str:
        """The method's name in the help files, e.g. "chunk.fixed"."""
        return f"{self.stage}.{self.name}"


# ─── The menu ───────────────────────────────────────────────────────────────

ALL_METHODS = [
    #      stage       name            function        settings
    Method("chunk",    "fixed",        chunk_fixed,    FixedSettings),
    Method("chunk",    "sentence",     chunk_sentence, SentenceSettings),
    Method("embed",    "fake-hash",    embed_fake,     FakeEmbedSettings,    fake=True),
    Method("embed",    "openai-small", embed_openai_small, NoSettings,       needs_key=KEY_NAME),
    Method("store",    "memory",       memory_store,   NoSettings),
    Method("retrieve", "dense",        retrieve_dense, DenseSettings),
    Method("generate", "fake-extract", generate_fake,  FakeGenerateSettings, fake=True),
    Method("generate", "grounded",     generate_grounded, GroundedSettings),
    Method("judge",    "fake-overlap", judge_fake,     FakeJudgeSettings,    fake=True),
    Method("judge",    "rubric",       judge_rubric,   RubricSettings),
]


# ─── Looking things up ──────────────────────────────────────────────────────

def methods_of(stage: str) -> list[Method]:
    """Every way of doing one stage, in name order."""
    found = [method for method in ALL_METHODS if method.stage == stage]
    return sorted(found, key=lambda method: method.name)


def find_method(stage: str, name: str) -> Method:
    """The method with this name. An unknown name is an error that lists the known ones."""
    for method in ALL_METHODS:
        if method.stage == stage and method.name == name:
            return method

    known = [method.name for method in methods_of(stage)]
    raise KeyError(f"No method '{name}' for stage '{stage}'. Available: {known}")
