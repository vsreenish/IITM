"""The run store keeps everything, gives it back unchanged, and refuses edits."""
import sqlite3

import pytest

from src.workbench.config import StageChoice, offline_config
from src.workbench.compare import compare
from src.workbench.export import FAKE_BANNER, evidence_markdown, export_evidence
from src.workbench.runner import run_pipeline
from src.workbench.runstore import RunStore
from tests.conftest import FIXTURE_CORPUS, FIXTURE_GOLDEN

STRICT = offline_config(generate=StageChoice(method="fake-extract", settings={"abstain_below": 0.6}))


def run(store, config=None, label="baseline"):
    return run_pipeline(config or offline_config(), FIXTURE_CORPUS, FIXTURE_GOLDEN, label, store=store)


def test_round_trip(store):
    saved = run(store)
    loaded = store.load_run(saved.manifest.run_id)
    assert loaded.manifest == saved.manifest and loaded.kpis == saved.kpis
    assert loaded.results == saved.results and loaded.calls == saved.calls
    listed = store.list_runs()
    assert [r["manifest"].run_id for r in listed] == [saved.manifest.run_id]
    with pytest.raises(KeyError):
        store.load_run("nope")


def test_survives_reopening(tmp_path):
    first = RunStore(tmp_path / "r.db")
    saved = run(first)
    first.close()
    second = RunStore(tmp_path / "r.db")
    assert second.load_run(saved.manifest.run_id).kpis == saved.kpis
    second.close()


@pytest.mark.parametrize("statement", [
    "UPDATE runs SET label = 'better'",
    "DELETE FROM runs",
    "UPDATE question_results SET correct = 1",
    "DELETE FROM question_results",
    "UPDATE model_calls SET cost_usd = 0",
    "DELETE FROM model_calls",
    "UPDATE decisions SET reason = 'x'",
    "DELETE FROM decisions",
])
def test_recorded_evidence_cannot_be_changed(store, statement):
    a, b = run(store), run(store, STRICT, "strict")
    store.add_decision("generate", "Which threshold?", a.manifest.run_id, [b.manifest.run_id], "A is better", "")
    raw = sqlite3.connect(store.path)
    with pytest.raises(sqlite3.DatabaseError, match="append-only"):
        raw.execute(statement)
    raw.close()


def test_a_run_cannot_be_saved_twice(store):
    saved = run(store)
    with pytest.raises(sqlite3.IntegrityError):
        store.save_run(saved)


def test_compare_shows_what_broke(store):
    a, b = run(store), run(store, STRICT, "strict")
    c = compare(a, b)
    assert c.differing_stages == ["generate"]
    assert c.setting_changes == ["generate.fake-extract: abstain_below 0.15 → 0.6"]
    assert (c.fixed, c.broke) == (0, 1)
    assert {q.question_id: q.change for q in c.questions}["f4"] == "BROKE"
    success = next(k for k in c.kpis if k.key == "task_success_rate")
    assert (success.a_text, success.b_text, success.delta_text, success.better) == ("5 / 5 (100%)", "4 / 5 (80%)", "-20 pts", "a")
    hit = next(k for k in c.kpis if k.key == "retrieval_hit_rate")
    assert hit.better == "same" and hit.delta_text == "0"
    tools = next(k for k in c.kpis if k.key == "tool_success_rate")
    assert tools.better == "n/a" and tools.a_text == "N/A (W13 — no tools yet)"
    assert any("stand-ins" in w for w in c.warnings)
    assert compare(b, a).fixed == 1, "the comparison reads in the other direction too"


def test_compare_warns_when_the_comparison_is_unfair(store, tmp_path):
    a = run(store)
    two_changes = offline_config(chunk=StageChoice(method="fixed"),
                                 retrieve=StageChoice(method="dense", settings={"k": 1}))
    assert any("More than one stage" in w for w in compare(a, run(store, two_changes, "two")).warnings)
    assert any("same configuration" in w for w in compare(a, run(store, label="again")).warnings)

    other_judge = offline_config(judge=StageChoice(method="fake-overlap", settings={"correct_at": 0.9}))
    assert any("judge differs" in w for w in compare(a, run(store, other_judge, "judge")).warnings)

    shorter = tmp_path / "golden.jsonl"
    shorter.write_text("\n".join(FIXTURE_GOLDEN.read_text(encoding="utf-8").splitlines()[:3]), encoding="utf-8")
    other_ruler = run_pipeline(offline_config(), FIXTURE_CORPUS, shorter, "short", store=store)
    assert any("golden sets differ" in w for w in compare(a, other_ruler).warnings)


def test_offline_and_live_runs_are_never_compared(store):
    a = run(store)
    live = a.model_copy(deep=True)
    live.manifest.mode = "live"
    with pytest.raises(ValueError, match="never compared"):
        compare(a, live)


def test_decision_and_evidence(store, tmp_path):
    a, b = run(store), run(store, STRICT, "strict")
    with pytest.raises(ValueError):
        store.add_decision("generate", "Which threshold?", a.manifest.run_id, [b.manifest.run_id], "  ", "")
    with pytest.raises(KeyError):
        store.add_decision("generate", "Which threshold?", "missing", [], "because", "")
    did = store.add_decision("generate", "Which abstention threshold?", a.manifest.run_id, [b.manifest.run_id],
                             "0.15 keeps f4; 0.6 declines it.", "When a real embedder replaces the stand-in.")
    d = store.load_decision(did)
    assert d.chosen_run == a.manifest.run_id and d.rejected_runs == [b.manifest.run_id]

    text = evidence_markdown(store, did)
    assert FAKE_BANNER in text, "offline evidence must say so"
    assert a.manifest.run_id in text and b.manifest.run_id in text
    assert "abstain_below 0.6 → 0.15" in text and "Questions fixed: 1, broken: 0" in text
    assert "| Task success rate | 5 / 5 (100%) | 4 / 5 (80%) |" in text
    assert "N/A (W13 — no tools yet)" in text and "N/A (W17 — no HITL yet)" in text

    path = export_evidence(store, did, tmp_path / "evidence")
    assert path.name == f"decision-{did:03d}-which-abstention-threshold.md"
    assert path.read_text(encoding="utf-8") == text
