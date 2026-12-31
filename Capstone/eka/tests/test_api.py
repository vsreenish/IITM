"""The /ask service: authentication, the locked answer shape, request logging and cost tracking."""
import json
import logging

import pytest
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.rag.generate import ABSTAIN_MESSAGE
from src.rag.naive_rag import RagPipeline
from src.workbench.config import StageChoice, offline_config
from tests.conftest import FIXTURE_CORPUS

TOKEN = "test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
QUESTION = {"question": "How many days of annual leave do full-time employees receive?"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("EKA_API_TOKEN", TOKEN)
    return TestClient(create_app(RagPipeline.from_folder(FIXTURE_CORPUS, offline_config())))


def test_health_needs_no_token(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["schema_version"] == "v1"
    assert body["mode"] == "offline stand-ins" and body["index_ready"] is True


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "Basic abc"},
                                     {"Authorization": f"Bearer {TOKEN}x"}])
def test_ask_rejects_a_missing_or_wrong_token(client, headers):
    response = client.post("/ask", json=QUESTION, headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert "content" not in response.json()


def test_no_configured_token_means_closed_not_open(client, monkeypatch):
    monkeypatch.delenv("EKA_API_TOKEN")
    assert client.post("/ask", json=QUESTION, headers=AUTH).status_code == 503
    assert client.post("/ask", json=QUESTION).status_code == 503


def test_ask_returns_the_six_field_answer(client):
    response = client.post("/ask", json=QUESTION, headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"content", "cost_usd", "retries", "confidence", "sources", "schema_version"}
    assert "25 days" in body["content"] and body["sources"] == ["leave#1"]
    assert body["schema_version"] == "v1" and body["retries"] == 0
    assert body["cost_usd"] > 0 and 0.0 <= body["confidence"] <= 1.0


def test_a_question_outside_the_documents_is_declined(client):
    body = client.post("/ask", json={"question": "What is the dress code for client meetings?"}, headers=AUTH).json()
    assert body["content"] == ABSTAIN_MESSAGE and body["sources"] == []


@pytest.mark.parametrize("payload", [{}, {"question": ""}, {"question": 5}, {"q": "hello"}])
def test_bad_requests_are_rejected(client, payload):
    assert client.post("/ask", json=payload, headers=AUTH).status_code == 422


def test_every_request_is_logged_without_the_question(client, caplog):
    with caplog.at_level(logging.INFO, logger="eka.api"):
        ok = client.post("/ask", json=QUESTION, headers=AUTH)
        denied = client.post("/ask", json=QUESTION)
    lines = [json.loads(r.getMessage()) for r in caplog.records if r.name == "eka.api"]
    assert [(line["path"], line["status"]) for line in lines] == [("/ask", 200), ("/ask", 401)]
    assert lines[0]["request_id"] == ok.headers["X-Request-ID"] != denied.headers["X-Request-ID"]
    assert lines[0]["latency_ms"] >= 0 and lines[0]["cost_usd"] > 0 and lines[1]["cost_usd"] is None
    assert "annual leave" not in caplog.text, "the question text must not reach the log"


def test_cost_is_reported_and_totalled(client):
    assert client.get("/usage").status_code == 401
    first = client.post("/ask", json=QUESTION, headers=AUTH)
    second = client.post("/ask", json=QUESTION, headers=AUTH)
    client.post("/ask", json=QUESTION)                      # rejected: must not be counted
    assert float(first.headers["X-Cost-USD"]) == pytest.approx(first.json()["cost_usd"], abs=1e-6)
    assert "X-Cost-USD" not in client.get("/health").headers
    usage = client.get("/usage", headers=AUTH).json()
    assert usage["queries"] == 2
    assert usage["total_cost_usd"] == pytest.approx(first.json()["cost_usd"] + second.json()["cost_usd"])
    assert usage["cost_per_query_usd"] == pytest.approx(usage["total_cost_usd"] / 2)


def test_a_failing_pipeline_gives_a_clean_error_and_is_logged(monkeypatch, caplog):
    monkeypatch.setenv("EKA_API_TOKEN", TOKEN)
    always_fails = offline_config(generate=StageChoice(method="fake-extract", settings={"fail_rate": 1.0, "delay_ms": 0}))
    client = TestClient(create_app(RagPipeline.from_folder(FIXTURE_CORPUS, always_fails)))
    with caplog.at_level(logging.INFO, logger="eka.api"):
        response = client.post("/ask", json=QUESTION, headers=AUTH)
    assert response.status_code == 503 and "try again" in response.json()["detail"]
    assert "Traceback" not in response.text and "TransientError" not in response.text
    assert "ask failed" in caplog.text


def test_the_default_app_serves_the_capstone_corpus(monkeypatch):
    monkeypatch.setenv("EKA_API_TOKEN", TOKEN)
    client = TestClient(create_app())
    assert client.get("/health").json()["index_ready"] is False, "the index is built on first use"
    body = client.post("/ask", json={"question": "Does Northwind operate a sabbatical scheme?"}, headers=AUTH).json()
    assert body["sources"] and body["sources"][0].startswith("hr-leave-policy#")
    assert client.get("/health").json()["index_ready"] is True
