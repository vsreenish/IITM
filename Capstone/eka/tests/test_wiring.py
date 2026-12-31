"""Wiring test: with stand-ins throughout, the whole pipeline runs and every record adds up.

The fixture corpus is built so that the right answer to each question is known
in advance, which lets these tests assert exact outcomes.
"""
import pytest

from src.eval.kpi import ALL_NUMBERS, SUPPORTING, compute_kpis, find_kpi, format_value, headline, kpi_counts, snapshot
from src.eval.metrics import evidence_found, percentile
from src.rag.generate import ABSTAIN_MESSAGE
from src.rag.types import Chunk, Hit
from src.workbench.config import StageChoice, offline_config
from src.pipeline.calls import CallRecorder, FakeClock, TransientError
from src.workbench.runner import run_pipeline
from tests.conftest import FIXTURE_CORPUS, FIXTURE_GOLDEN


def run(config=None, label="wiring", store=None):
    return run_pipeline(config or offline_config(), FIXTURE_CORPUS, FIXTURE_GOLDEN, label, store=store)


def test_known_answers_come_out():
    record = run()
    by_id = {r.question_id: r for r in record.results}
    assert len(by_id) == 5
    expected_top = {"f1": ("leave", "1"), "f2": ("leave", "2"), "f3": ("expenses", "1"), "f4": ("laptops", "2")}
    for qid, (doc, section) in expected_top.items():
        r = by_id[qid]
        top = r.retrieved[0]
        assert (top.doc_id, top.section_ids) == (doc, [section]), f"{qid}: wrong chunk ranked first"
        assert r.hit_doc and r.hit_section and r.reciprocal_rank == 1.0
        assert r.sources == [f"{doc}#{section}"] and not r.abstained and r.correct
    assert "25 days" in by_id["f1"].answer and "2 hours" in by_id["f4"].answer
    refusal = by_id["f5"]
    assert refusal.abstained and refusal.answer == ABSTAIN_MESSAGE and refusal.correct
    assert refusal.hit_doc is None and refusal.sources == []


def test_every_stage_ran_and_was_recorded():
    record = run()
    m = record.manifest
    assert m.mode == "fake" and m.clock == "simulated"
    assert m.n_docs == 3 and m.n_questions == 5 and m.index_stats["n_chunks"] > 0
    assert m.models == ["fake-embed", "fake-judge", "fake-llm"]
    assert set(m.config) == {"chunk", "embed", "store", "retrieve", "generate", "judge"}
    assert m.config_hash == offline_config().hash()

    index_calls = [c for c in record.calls if c.question_id is None]
    assert [c.stage for c in index_calls] == ["embed"], "the corpus is embedded in one recorded call"
    assert m.index_cost_usd == pytest.approx(index_calls[0].cost_usd)
    for r in record.results:
        stages = [c.stage for c in record.calls if c.question_id == r.question_id]
        assert stages == ["embed", "generate", "judge"], f"{r.question_id}: expected one call per stage"


def test_cost_and_latency_add_up():
    record = run()
    for r in record.results:
        calls = [c for c in record.calls if c.question_id == r.question_id]
        assert r.cost_usd == pytest.approx(sum(c.cost_usd for c in calls)) and r.cost_usd > 0
        assert r.cost_judge_usd == pytest.approx(sum(c.cost_usd for c in calls if c.stage == "judge"))
        # Simulated delays: 5 ms to embed the question, 200 ms to answer. The judge is not user-facing.
        assert r.stage_latency_ms == {"retrieve": 5.0, "generate": 200.0}
        assert r.latency_ms == 205.0
    assert record.kpis["latency_p50_ms"] == 205.0 and record.kpis["latency_p95_ms"] == 205.0
    assert record.kpis["cost_per_query_usd"] == pytest.approx(sum(r.cost_usd for r in record.results) / 5)


def test_kpis_for_the_known_run():
    k = run().kpis
    assert k["task_success_rate"] == 1.0 and k["retrieval_hit_rate"] == 1.0
    assert k["grounded_response_rate"] == 1.0 and k["hallucination_rate"] == 0.0
    assert k["abstention_accuracy"] == 1.0 and k["mrr"] == 1.0
    assert k["tool_success_rate"] is None and k["escalation_rate"] is None, "absent capability is N/A, not 0"
    assert all(kpi.key in k for kpi in ALL_NUMBERS)


def test_counts_are_shown_with_the_percentage():
    """A rate that counts questions reads "4 / 5 (80%)", as in the course's KPI snapshot."""
    strict = offline_config(generate=StageChoice(method="fake-extract", settings={"abstain_below": 0.6}))
    record = run(strict)
    counts = kpi_counts(record.results)
    assert counts == {"task_success_rate": (4, 5), "retrieval_hit_rate": (4, 4),
                      "retrieval_hit_rate_section": (4, 4), "abstention_accuracy": (1, 1)}
    for key, (hits, total) in counts.items():
        assert record.kpis[key] == pytest.approx(hits / total), f"{key}: the count and the rate disagree"
    success, grounded = find_kpi("task_success_rate"), find_kpi("grounded_response_rate")
    latency, tools = find_kpi("latency_p95_ms"), find_kpi("tool_success_rate")
    assert format_value(success, 0.8, (4, 5)) == "4 / 5 (80%)"
    assert format_value(grounded, 0.92) == "92%", "no count, so the percentage alone"
    assert headline(success, 0.8, (4, 5)) == ("4 / 5", "80%"), "a tile splits it over two lines"
    assert headline(latency, 205.0) == ("205 ms", None)
    assert headline(tools, None) == ("N/A (W13 — no tools yet)", None)
    assert format_value(tools, None) == "N/A (W13 — no tools yet)"
    assert format_value(find_kpi("escalation_rate"), None) == "N/A (W17 — no HITL yet)"


def test_snapshot_has_the_course_columns_and_eight_rows():
    strict = offline_config(generate=StageChoice(method="fake-extract", settings={"abstain_below": 0.6}))
    rows = snapshot(run(strict))
    assert [row.label for row in rows] == [
        "Task success rate", "Grounded response rate", "Hallucination rate", "Retrieval hit rate (document)",
        "Tool success rate", "Cost per query", "Latency P50 / P95", "Escalation rate"]
    by_label = {row.label: row for row in rows}
    success = by_label["Task success rate"]
    assert success.value == "4 / 5 (80%)" and success.notes == "Not successful: f4"
    assert success.how_measured == "Stand-in judge vs ideal answer", "an offline judge is named as a stand-in"
    assert by_label["Retrieval hit rate (document)"].how_measured == "Source doc in top-3"
    assert by_label["Latency P50 / P95"].value == "205 ms / 205 ms"
    assert by_label["Latency P50 / P95"].how_measured == "Simulated time per question"
    assert by_label["Tool success rate"].value == "N/A (W13 — no tools yet)"
    assert by_label["Escalation rate"].how_measured == "—"

    one_chunk = offline_config(retrieve=StageChoice(method="dense", settings={"k": 1}))
    assert snapshot(run(one_chunk))[3].how_measured == "Source doc in top-1", "it follows the run's settings"
    supporting = snapshot(run(), SUPPORTING)
    assert [row.label for row in supporting] == [kpi.label for kpi in SUPPORTING]
    assert all(row.how_measured for row in supporting)


def test_offline_runs_repeat_exactly():
    a, b = run(), run()
    assert a.kpis == b.kpis
    assert [r.model_dump() for r in a.results] == [r.model_dump() for r in b.results]
    assert a.manifest.run_id != b.manifest.run_id


def test_a_worse_setting_shows_up_in_the_numbers():
    """Declining below 0.6 turns away f4 (top score 0.48), so success must fall by exactly one question."""
    strict = offline_config(generate=StageChoice(method="fake-extract", settings={"abstain_below": 0.6}))
    record = run(strict)
    wrong = [r.question_id for r in record.results if not r.correct]
    assert wrong == ["f4"]
    assert record.kpis["task_success_rate"] == pytest.approx(0.8)
    assert record.kpis["retrieval_hit_rate"] == 1.0, "retrieval was untouched"


def test_transient_failures_are_retried_and_counted():
    flaky = offline_config(generate=StageChoice(method="fake-extract", settings={"fail_rate": 0.4, "seed": 1}))
    record = run(flaky)
    assert sum(r.retries for r in record.results) > 0, "the seed should produce at least one retry"
    slowest = max(record.results, key=lambda r: r.retries)
    assert slowest.latency_ms > 205.0, "a retry costs time"
    assert record.kpis["latency_p95_ms"] > record.kpis["latency_p50_ms"] or all(r.retries for r in record.results)


def test_a_question_that_keeps_failing_is_recorded_not_hidden():
    broken = offline_config(generate=StageChoice(method="fake-extract", settings={"fail_rate": 1.0}))
    record = run(broken)
    assert all(r.error and "TransientError" in r.error for r in record.results)
    assert all(not r.correct and r.judge is None for r in record.results)
    assert record.kpis["task_success_rate"] == 0.0
    assert record.kpis["grounded_response_rate"] is None, "nothing was answered, so grounding is N/A"


# --- the pieces underneath ---------------------------------------------------

def test_the_recorder_retries_then_gives_up():
    recorder, attempts = CallRecorder(FakeClock()), []

    def always_fails():
        attempts.append(1)
        raise TransientError("boom")

    with pytest.raises(TransientError):
        recorder.call_model("generate", "fake-llm", always_fails)
    assert len(attempts) == 3 and recorder.calls == []
    assert recorder.clock.now() == pytest.approx(0.2 + 0.4), "the wait doubles between tries"


def test_unknown_model_has_no_silent_price():
    with pytest.raises(KeyError):
        CallRecorder(FakeClock()).call_model("generate", "no-such-model", lambda: ("x", 1, 1))


def _hit(doc, sections, rank):
    return Hit(chunk=Chunk(chunk_id=f"{doc}:c{rank}", doc_id=doc, text="t", start=0, end=1,
                           section_ids=sections), score=1.0 / rank, rank=rank)


def test_evidence_found():
    hits = [_hit("a", ["1"], 1), _hit("b", ["2", "3"], 2), _hit("a", ["4"], 3)]
    assert evidence_found(hits, ["b#3"]) == {"hit_doc": True, "hit_section": True, "section_recall": 1.0,
                                             "reciprocal_rank": 0.5}
    two = evidence_found(hits, ["a#1", "c#1"])
    assert two["hit_doc"] is False and two["hit_section"] is False and two["section_recall"] == 0.5
    wrong_section = evidence_found(hits, ["a#9"])
    assert wrong_section["hit_doc"] is True and wrong_section["hit_section"] is False
    assert wrong_section["reciprocal_rank"] == 0.0
    assert evidence_found(hits, ["b"])["hit_section"] is True, "a document-only reference needs no section"


def test_percentile_is_nearest_rank():
    values = [float(v) for v in range(1, 21)]
    assert percentile(values, 50) == 11.0 and percentile(values, 95) == 20.0
    assert percentile([7.0], 95) == 7.0
    with pytest.raises(ValueError):
        percentile([], 50)


def test_kpis_need_results():
    with pytest.raises(ZeroDivisionError):
        compute_kpis([])
