"""The OpenAI embedder, tested without calling OpenAI.

ScriptedOpenAI stands in for the OpenAI library's client: it returns a vector
for each text it is sent, and remembers every request.
"""
import hashlib
from types import SimpleNamespace

import httpx
import numpy as np
import openai
import pytest

from src.pipeline.calls import CallRecorder, FakeClock
from src.rag.embeddings import EMBED_SMALL, embed_openai_small
from src.rag.types import NoSettings
from src.workbench.config import StageChoice, offline_config
from src.workbench.runner import run_pipeline
from tests.conftest import FIXTURE_CORPUS, FIXTURE_GOLDEN

TOKENS_PER_TEXT = 10


class ScriptedOpenAI:
    """Takes the place of the OpenAI client. `fail_first` requests fail with a timeout."""

    def __init__(self, fail_first: int = 0) -> None:
        self.requests: list[list[str]] = []     # the texts of each request, in order
        self.failures_left = fail_first
        self.embeddings = self                  # so that client.embeddings.create(...) works

    def create(self, model: str, input: list[str]):
        if self.failures_left:
            self.failures_left -= 1
            raise openai.APITimeoutError(request=httpx.Request("POST", "https://example.invalid"))

        self.requests.append(list(input))
        return SimpleNamespace(
            data=[SimpleNamespace(embedding=vector_for(text)) for text in input],
            usage=SimpleNamespace(total_tokens=TOKENS_PER_TEXT * len(input)),
        )


def vector_for(text: str) -> list[float]:
    """Eight numbers worked out from the text: the same text always gives the same eight."""
    digest = hashlib.md5(text.encode()).digest()
    return [float(byte) + 1.0 for byte in digest[:8]]


@pytest.fixture
def scripted(monkeypatch):
    """Every OpenAI embedding request in the test goes to a ScriptedOpenAI instead."""
    client = ScriptedOpenAI()
    monkeypatch.setattr("src.rag.embeddings.openai_client", lambda: client)
    return client


# ─── The embedder ───────────────────────────────────────────────────────────

def test_texts_are_sent_100_at_a_time_and_come_back_in_order(scripted):
    texts = [f"chunk number {number}" for number in range(250)]
    recorder = CallRecorder(FakeClock())

    vectors = embed_openai_small(texts, NoSettings(), recorder)

    assert [len(request) for request in scripted.requests] == [100, 100, 50]
    assert vectors.shape == (250, 8) and vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5), "vectors have length 1"
    for row in (0, 99, 100, 249):
        expected = np.array(vector_for(texts[row]))
        assert np.allclose(vectors[row], expected / np.linalg.norm(expected)), "row order is text order"

    # One recorded call per request, with the tokens the service reported.
    assert [(call.stage, call.model, call.tokens_in) for call in recorder.calls] == [
        ("embed", EMBED_SMALL, 1000), ("embed", EMBED_SMALL, 1000), ("embed", EMBED_SMALL, 500)]
    total_cost = sum(call.cost_usd for call in recorder.calls)
    assert total_cost == pytest.approx(2500 * 0.02 / 1_000_000), "$0.02 per million tokens"


def test_a_passing_failure_is_tried_again_and_counted(monkeypatch):
    client = ScriptedOpenAI(fail_first=1)
    monkeypatch.setattr("src.rag.embeddings.openai_client", lambda: client)
    recorder = CallRecorder(FakeClock())

    vectors = embed_openai_small(["one text"], NoSettings(), recorder)

    assert vectors.shape == (1, 8)
    (call,) = recorder.calls
    assert call.retries == 1, "the timeout was retried, and the retry was written down"


# ─── In a run ───────────────────────────────────────────────────────────────

def test_a_run_with_the_openai_embedder_keeps_and_reuses_its_embeddings(scripted):
    config = offline_config(
        embed=StageChoice(method="openai-small"),
        generate=StageChoice(method="fake-extract", settings={"delay_ms": 0}),   # no waiting in a test
    )

    first = run_pipeline(config, FIXTURE_CORPUS, FIXTURE_GOLDEN, "first")
    chunks = first.manifest.index_stats["n_chunks"]
    assert first.manifest.index_stats["embeddings_built"] == chunks
    assert first.manifest.index_cost_usd == pytest.approx(chunks * TOKENS_PER_TEXT * 0.02 / 1_000_000)
    assert EMBED_SMALL in first.manifest.models
    assert first.manifest.clock == "real", "a real model is called, so real time is measured"
    assert first.manifest.mode == "fake", "the answerer and the judge are still stand-ins"

    requests_so_far = len(scripted.requests)
    second = run_pipeline(config, FIXTURE_CORPUS, FIXTURE_GOLDEN, "second")
    assert second.manifest.index_stats["embeddings_reused"] == chunks
    assert second.manifest.index_cost_usd == 0

    # The only requests of the second run are its five questions, one each.
    new_requests = scripted.requests[requests_so_far:]
    assert [len(request) for request in new_requests] == [1, 1, 1, 1, 1]
    assert second.kpis["retrieval_hit_rate"] == first.kpis["retrieval_hit_rate"]


def test_an_all_stand_in_run_keeps_the_simulated_clock():
    record = run_pipeline(offline_config(), FIXTURE_CORPUS, FIXTURE_GOLDEN, "offline")
    assert record.manifest.clock == "simulated" and record.manifest.mode == "fake"
