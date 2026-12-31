"""projects.py — where things live on disk.

A project is a set of documents (a corpus) and its golden set. There are two:

    northwind   the capstone corpus: 16 Northwind Ltd documents
    fixture     three short test documents with five questions, used by the tests

Four places can be moved with an environment variable (the tests do this, so
that they never touch the real files):

    EKA_GOLDEN_PATH       the capstone golden set     default: data/golden_set_full.jsonl
    EKA_RESULTS_DB        the run store               default: results.db
    EKA_EVIDENCE_DIR      exported evidence tables    default: docs/evidence/
    EKA_EMBEDDING_CACHE   the kept embeddings         default: .cache/embedding_cache.db
"""
from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel

# The eka folder: two levels above this file's folder.
ROOT = Path(__file__).resolve().parents[2]


class Project(BaseModel):
    key: str
    name: str
    corpus_dir: Path
    golden_path: Path
    locked: bool = False        # a locked golden set can be read and run, but not edited
    capstone: bool = False      # the Milestone 1 corpus requirements apply


def projects() -> dict[str, Project]:
    """The known projects, by key."""
    northwind_golden = os.environ.get("EKA_GOLDEN_PATH") or ROOT / "data" / "golden_set_full.jsonl"

    northwind = Project(
        key="northwind",
        name="Northwind Ltd (capstone corpus)",
        corpus_dir=ROOT / "data" / "corpus",
        golden_path=Path(northwind_golden),
        capstone=True,
    )
    fixture = Project(
        key="fixture",
        name="Test fixture (3 short documents)",
        corpus_dir=ROOT / "tests" / "fixtures" / "corpus",
        golden_path=ROOT / "tests" / "fixtures" / "golden.jsonl",
        locked=True,
    )
    return {"northwind": northwind, "fixture": fixture}


def results_db() -> Path:
    return Path(os.environ.get("EKA_RESULTS_DB") or ROOT / "results.db")


def evidence_dir() -> Path:
    return Path(os.environ.get("EKA_EVIDENCE_DIR") or ROOT / "docs" / "evidence")


def embedding_cache_db() -> Path:
    return Path(os.environ.get("EKA_EMBEDDING_CACHE") or ROOT / ".cache" / "embedding_cache.db")


def relative(path: str | Path) -> str:
    """A path as written in a record: relative to the eka folder when it is inside it.

    A record then does not carry the name of the machine's own folders.
    """
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)
