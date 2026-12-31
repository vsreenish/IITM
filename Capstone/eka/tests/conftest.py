"""Shared test fixtures. Everything here runs offline."""
from pathlib import Path

import pytest

from src.ingest.loaders import load_corpus, parse_document
from src.workbench.runstore import RunStore

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_CORPUS = ROOT / "tests" / "fixtures" / "corpus"
FIXTURE_GOLDEN = ROOT / "tests" / "fixtures" / "golden.jsonl"
NORTHWIND_CORPUS = ROOT / "data" / "corpus"

AWKWARD = """# Awkward document

Some text before the first heading.

## 1. A table

| Grade | Days |
|---|---|
| A | 25 |
| B | 28 |

## 2. No punctuation

""" + "word " * 300 + """

## Notes

- first item
- second item

Final sentence. Another one! And a question?
"""


def contract_documents():
    """Documents every chunker must handle: the fixture corpus, the real corpus and an awkward one."""
    docs = load_corpus(FIXTURE_CORPUS) + load_corpus(NORTHWIND_CORPUS)
    return docs + [parse_document("awkward", AWKWARD)]


@pytest.fixture(autouse=True)
def own_embedding_cache(tmp_path, monkeypatch):
    """Every test starts with an empty embedding cache of its own, never the real one."""
    monkeypatch.setenv("EKA_EMBEDDING_CACHE", str(tmp_path / "embedding_cache.db"))


@pytest.fixture
def store(tmp_path):
    s = RunStore(tmp_path / "results.db")
    yield s
    s.close()
