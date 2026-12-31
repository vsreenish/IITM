"""Contract tests: every method on the menu must obey the rules of its stage.

Each test runs once for every method of a stage (see src/workbench/menu.py), so
a method added to the menu is tested without writing a new test. A method that
needs a paid model or a server is skipped unless EKA_LIVE_TESTS=1.
"""
import os

import numpy as np
import pytest

from src.eval.golden import load_golden
from src.ingest.loaders import load_corpus
from src.pipeline.calls import CallRecorder, FakeClock
from src.pipeline.models import Answer
from src.rag.generate import to_answer
from src.rag.index import build_index
from src.rag.types import Chunk, Generation, JudgeScore
from src.workbench.config import StageChoice, offline_config
from src.workbench.menu import ALL_METHODS, STAGES, methods_of
from tests.conftest import FIXTURE_CORPUS, FIXTURE_GOLDEN, contract_documents

LIVE = os.environ.get("EKA_LIVE_TESTS") == "1"


def every_method_of(stage: str, offline_only: bool = False):
    """One test case per method of the stage, named after the method."""
    cases = []
    for method in methods_of(stage):
        needs_a_live_model = offline_only and not method.fake and not LIVE
        skip = pytest.mark.skipif(needs_a_live_model, reason="needs a live model; set EKA_LIVE_TESTS=1")
        cases.append(pytest.param(method, id=method.key, marks=skip))
    return cases


def new_recorder() -> CallRecorder:
    return CallRecorder(FakeClock())


def test_every_stage_has_a_method():
    for stage in STAGES:
        assert methods_of(stage), f"no method on the menu for stage '{stage}'"


def test_unknown_settings_are_rejected():
    for method in ALL_METHODS:
        with pytest.raises(Exception):
            method.settings_class(no_such_setting=1)


# ─── Chunkers ───────────────────────────────────────────────────────────────

def settings_to_try(method):
    """The default settings, plus a small chunk size that forces many cuts."""
    tries = [method.settings_class()]
    names = method.settings_class.model_fields
    if "size" in names:
        small = {"size": 80, "overlap": 10} if "overlap" in names else {"size": 80}
        tries.append(method.settings_class(**small))
    return tries


@pytest.mark.parametrize("method", every_method_of("chunk"))
def test_chunker_contract(method):
    for settings in settings_to_try(method):
        for document in contract_documents():
            chunks = method.function(document, settings)
            assert chunks, f"{document.doc_id}: no chunks"

            covered = np.zeros(len(document.text), dtype=bool)
            for chunk in chunks:
                assert chunk.text == document.text[chunk.start:chunk.end], \
                    "chunk text must be an exact slice of the document"
                assert chunk.text == chunk.text.strip() and chunk.text, "chunks are non-empty and trimmed"
                assert chunk.doc_id == document.doc_id
                assert chunk.section_ids == document.sections_in(chunk.start, chunk.end)
                assert chunk.section_ids, "a chunk knows its section"
                assert chunk.metadata == document.metadata
                if hasattr(settings, "size"):
                    assert len(chunk.text) <= settings.size, f"{chunk.chunk_id} is longer than the stated maximum"
                covered[chunk.start:chunk.end] = True

            lost = [character for character, kept in zip(document.text, covered)
                    if not kept and not character.isspace()]
            assert not lost, f"{document.doc_id}: {len(lost)} characters of text are in no chunk"

            ids = [chunk.chunk_id for chunk in chunks]
            assert len(ids) == len(set(ids)), "chunk ids are unique"
            starts = [chunk.start for chunk in chunks]
            assert starts == sorted(starts), "chunks are in document order"
            assert method.function(document, settings) == chunks, "same input, same chunks"


# ─── Embedders ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("method", every_method_of("embed", offline_only=True))
def test_embedder_contract(method):
    texts = ["Annual leave is 25 days.", "Laptops are replaced every 4 years.", "Annual leave is 25 days."]
    recorder = new_recorder()
    vectors = method.function(texts, method.settings_class(), recorder)

    assert vectors.shape[0] == len(texts) and vectors.ndim == 2
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5), "vectors have length 1"
    # A hosted model does not return exactly the same numbers for the same text
    # every time: they differ around the fourth decimal place. So "the same" is
    # checked to three decimal places.
    assert np.allclose(vectors[0], vectors[2], atol=1e-3), "same text, same vector"
    assert not np.allclose(vectors[0], vectors[1]), "different texts, different vectors"

    (call,) = recorder.calls
    assert call.stage == "embed" and call.tokens_in > 0, "the call was recorded"
    again = method.function(texts, method.settings_class(), new_recorder())
    assert np.allclose(again, vectors, atol=1e-3), "the same again, to three decimal places"


# ─── Stores ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("method", every_method_of("store"))
def test_store_contract(method):
    random_numbers = np.random.default_rng(0)
    vectors = random_numbers.normal(size=(8, 16)).astype(np.float32)
    chunks = [Chunk(chunk_id=f"d:c{i}", doc_id="d", text=f"text {i}", start=i, end=i + 1, section_ids=["1"])
              for i in range(8)]

    store = method.function(method.settings_class())
    assert store.search(vectors[0], 3) == []

    store.add(chunks[:5], vectors[:5])
    store.add(chunks[5:], vectors[5:])
    assert len(store) == 8

    for k in (1, 3, 20):
        hits = store.search(vectors[2], k)
        scores = [hit.score for hit in hits]
        assert len(hits) == min(k, 8)
        assert [hit.rank for hit in hits] == list(range(1, len(hits) + 1))
        assert scores == sorted(scores, reverse=True)
        assert hits[0].chunk.chunk_id == "d:c2" and hits[0].score == pytest.approx(1.0, abs=1e-5)

    with pytest.raises(ValueError):
        store.add(chunks[:2], vectors[:3])


# ─── Retrievers ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("method", every_method_of("retrieve"))
def test_retriever_contract(method):
    recorder = new_recorder()
    index = build_index(load_corpus(FIXTURE_CORPUS), offline_config(), recorder)
    stored_ids = {chunk.chunk_id for chunk in index.chunks}

    for k in (1, 3):
        has_k = "k" in method.settings_class.model_fields
        settings = method.settings_class(k=k) if has_k else method.settings_class()
        hits = method.function("How many days of annual leave do employees receive?", index, settings, recorder)
        scores = [hit.score for hit in hits]

        assert 1 <= len(hits) <= k
        assert all(hit.chunk.chunk_id in stored_ids for hit in hits), "only stored chunks are returned"
        assert [hit.rank for hit in hits] == list(range(1, len(hits) + 1))
        assert scores == sorted(scores, reverse=True)
        assert len({hit.chunk.chunk_id for hit in hits}) == len(hits), "no chunk is returned twice"


# ─── Generators ─────────────────────────────────────────────────────────────

@pytest.mark.parametrize("method", every_method_of("generate", offline_only=True))
def test_generator_contract(method):
    recorder = new_recorder()
    index = build_index(load_corpus(FIXTURE_CORPUS), offline_config(), recorder)
    retriever, retrieve_settings = offline_config().method_and_settings("retrieve")

    for question in load_golden(FIXTURE_GOLDEN):
        hits = retriever.function(question.question, index, retrieve_settings, recorder)
        calls_before = len(recorder.calls)
        generation = method.function(question.question, hits, method.settings_class(), recorder)

        assert isinstance(generation, Generation) and generation.content
        retrieved_refs = {ref for hit in hits for ref in hit.chunk.source_refs}
        assert set(generation.sources) <= retrieved_refs, "an answer may cite only what was retrieved"
        assert 0.0 <= generation.confidence <= 1.0
        assert not (generation.abstained and generation.sources), "a declined answer cites nothing"

        calls = recorder.calls[calls_before:]
        assert all(call.stage == "generate" for call in calls)

        answer = to_answer(generation, calls)
        assert set(Answer.model_fields) == {"content", "cost_usd", "retries", "confidence", "sources",
                                            "schema_version"}
        assert answer.schema_version == "v1"
        if not generation.abstained:
            # An answer can be declined on its score alone, without a model call.
            # An answer that was written always has a recorded call and a cost.
            assert calls and answer.cost_usd > 0, "the call was recorded"

    nothing_retrieved = method.function("Anything at all?", [], method.settings_class(), recorder)
    assert nothing_retrieved.abstained, "with nothing retrieved, the only honest answer is to decline"


# ─── Judges ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("method", every_method_of("judge", offline_only=True))
def test_judge_contract(method):
    recorder = new_recorder()
    index = build_index(load_corpus(FIXTURE_CORPUS), offline_config(), recorder)
    retriever, retrieve_settings = offline_config().method_and_settings("retrieve")

    questions = {question.id: question for question in load_golden(FIXTURE_GOLDEN)}
    answerable, to_decline = questions["f1"], questions["f5"]
    hits = retriever.function(answerable.question, index, retrieve_settings, recorder)

    def judge(question, content, abstained=False):
        generation = Generation(content=content, sources=[], confidence=0.5, abstained=abstained)
        score = method.function(question, generation, hits, method.settings_class(), recorder)
        assert isinstance(score, JudgeScore) and score.reasoning
        for value in (score.faithfulness, score.relevance, score.completeness):
            assert 0.0 <= value <= 1.0
        return score

    assert judge(answerable, answerable.ideal_answer).correct, "the ideal answer itself is correct"
    assert not judge(answerable, "I don't know.", abstained=True).correct, \
        "declining an answerable question is wrong"
    assert judge(to_decline, "I don't know.", abstained=True).correct, \
        "declining an unanswerable question is right"
    assert not judge(to_decline, "The dress code is formal.").correct, \
        "answering an unanswerable question is wrong"
    assert recorder.calls[-1].stage == "judge"


# ─── Configurations ─────────────────────────────────────────────────────────

def test_offline_config_can_swap_any_stage():
    changed = offline_config(chunk=StageChoice(method="fixed", settings={"size": 200, "overlap": 20}))
    assert changed.differing_stages(offline_config()) == ["chunk"]
    assert changed.hash() != offline_config().hash()

    default_typed_in = offline_config(chunk=StageChoice(method="sentence", settings={"size": 500}))
    assert default_typed_in.hash() == offline_config().hash(), "a default typed in changes nothing"
