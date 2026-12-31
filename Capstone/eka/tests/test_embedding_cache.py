"""The embedding cache: a chunk that was embedded once is not embedded again.

Every test starts with an empty cache of its own (see own_embedding_cache in
conftest.py), so the first run of a test always builds everything.
"""
import shutil

import numpy as np

from src.rag.embedding_cache import EmbeddingCache, cache_key, embedder_name
from src.workbench.config import StageChoice, offline_config
from src.workbench.fakes import FakeEmbedSettings
from src.workbench.projects import embedding_cache_db
from src.workbench.runner import run_pipeline
from tests.conftest import FIXTURE_CORPUS, FIXTURE_GOLDEN


def run(config=None, corpus=FIXTURE_CORPUS):
    return run_pipeline(config or offline_config(), corpus, FIXTURE_GOLDEN, "cache-test")


def reused_and_built(record) -> tuple[int, int]:
    stats = record.manifest.index_stats
    return stats["embeddings_reused"], stats["embeddings_built"]


def index_calls(record) -> list:
    """The model calls made while building the index (they belong to no question)."""
    return [call for call in record.calls if call.question_id is None]


# ─── The key and the file ───────────────────────────────────────────────────

def test_the_key_depends_on_the_embedder_and_the_text():
    name = embedder_name("fake-hash", FakeEmbedSettings())
    assert name == "fake-hash · delay_ms 5.0, dim 512"

    key = cache_key(name, "Full-time employees receive 25 days.")
    assert key == cache_key(name, "Full-time employees receive 25 days."), "same two, same key"
    assert key != cache_key(name, "Full-time employees receive 26 days."), "one letter changed"

    shorter_vectors = embedder_name("fake-hash", FakeEmbedSettings(dim=256))
    assert key != cache_key(shorter_vectors, "Full-time employees receive 25 days.")


def test_vectors_are_kept_found_counted_and_deleted(tmp_path):
    vector = np.array([0.25, -0.5, 1.0], dtype=np.float32)

    with EmbeddingCache(tmp_path / "cache.db") as cache:
        assert cache.find("a") is None and cache.summary() == []
        cache.keep("model-one", {"a": vector, "b": vector * 2})
        cache.keep("model-two", {"c": vector})

    # The file is closed and opened again: what was kept is still there.
    with EmbeddingCache(tmp_path / "cache.db") as cache:
        assert np.array_equal(cache.find("a"), vector)
        assert np.array_equal(cache.find("b"), vector * 2)
        assert cache.summary() == [
            {"embedder": "model-one", "vectors": 2, "bytes": 24},      # 3 numbers of 4 bytes, twice
            {"embedder": "model-two", "vectors": 1, "bytes": 12},
        ]

        assert cache.delete("model-one") == 2
        assert cache.find("a") is None, "deleted"
        assert np.array_equal(cache.find("c"), vector), "the other embedder's vectors stay"


# ─── Runs ───────────────────────────────────────────────────────────────────

def test_the_second_run_embeds_nothing_and_gives_the_same_result():
    first, second = run(), run()
    chunks = first.manifest.index_stats["n_chunks"]

    assert reused_and_built(first) == (0, chunks)
    assert [call.stage for call in index_calls(first)] == ["embed"]
    assert first.manifest.index_cost_usd > 0

    assert reused_and_built(second) == (chunks, 0)
    assert index_calls(second) == [], "the embedder was not called for the chunks"
    assert second.manifest.index_cost_usd == 0

    assert second.kpis == first.kpis
    assert [r.model_dump() for r in second.results] == [r.model_dump() for r in first.results], \
        "reused vectors are exactly the vectors that were built"


def test_a_change_after_embedding_reuses_everything():
    chunks = run().manifest.index_stats["n_chunks"]

    one_chunk = offline_config(retrieve=StageChoice(method="dense", settings={"k": 1}))
    strict = offline_config(generate=StageChoice(method="fake-extract", settings={"abstain_below": 0.6}))
    for changed in (one_chunk, strict):
        assert reused_and_built(run(changed)) == (chunks, 0)


def test_a_new_way_of_chunking_embeds_only_the_chunks_that_are_new():
    run()

    smaller = offline_config(chunk=StageChoice(method="sentence", settings={"size": 120}))
    record = run(smaller)
    reused, built = reused_and_built(record)
    assert reused > 0, "a chunk whose text did not change is found"
    assert built > 0, "a chunk with new text is embedded"
    assert reused + built == record.manifest.index_stats["n_chunks"]

    assert reused_and_built(run(smaller)) == (reused + built, 0), "the new chunks were kept too"


def test_a_changed_embedder_setting_reuses_nothing():
    chunks = run().manifest.index_stats["n_chunks"]

    shorter_vectors = offline_config(embed=StageChoice(method="fake-hash", settings={"dim": 256}))
    assert reused_and_built(run(shorter_vectors)) == (0, chunks)

    with EmbeddingCache(embedding_cache_db()) as cache:
        kept = {line["embedder"]: line["vectors"] for line in cache.summary()}
    assert kept == {"fake-hash · delay_ms 5.0, dim 512": chunks,
                    "fake-hash · delay_ms 5.0, dim 256": chunks}


def test_editing_one_document_embeds_only_its_changed_chunks(tmp_path):
    corpus = tmp_path / "corpus"
    shutil.copytree(FIXTURE_CORPUS, corpus)
    chunks = run(corpus=corpus).manifest.index_stats["n_chunks"]

    # Change one number in one document.
    leave = corpus / "leave.md"
    text = leave.read_text(encoding="utf-8")
    assert "25 days" in text
    leave.write_text(text.replace("25 days", "26 days"), encoding="utf-8")

    reused, built = reused_and_built(run(corpus=corpus))
    assert built == 1, "only the chunk that holds the changed sentence"
    assert reused == chunks - 1

    answers = {r.question_id: r.answer for r in run(corpus=corpus).results}
    assert "26 days" in answers["f1"], "the answer comes from the new text, not from a stale vector"
