"""The golden set: saving, and the checks that guard it."""
import json

import pytest

from src.eval.golden import (GoldenQuestion, all_sources, appears_in, check_golden, coverage, describe, load_golden,
                             next_id, save_golden, source_text)
from src.ingest.loaders import load_corpus
from tests.conftest import FIXTURE_CORPUS, FIXTURE_GOLDEN, NORTHWIND_CORPUS


@pytest.fixture(scope="module")
def docs():
    return load_corpus(FIXTURE_CORPUS)


def q(**changes) -> GoldenQuestion:
    base = dict(id="q01", question="How many days of annual leave?", ideal_answer="25 days a year.",
                difficulty="easy", expected_sources=["leave#1"])
    return GoldenQuestion(**{**base, **changes})


def messages(issues, level=None):
    return [i.message for i in issues if level in (None, i.level)]


# --- saving -------------------------------------------------------------------

def test_save_and_load_round_trip(tmp_path):
    path = tmp_path / "nested" / "golden.jsonl"
    questions = [q(id="q02", tags=["HR", "Easy", " leave "], evidence=[" Full-time employees receive 25 days. "]),
                 q(id="q01", question="  Who approves leave?  ", difficulty="medium")]
    save_golden(path, questions)
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [line["id"] for line in lines] == ["q01", "q02"], "saved in id order"
    assert lines[1]["tags"] == ["HR", "leave", "easy"], "difficulty is kept as the last tag, once"
    assert lines[0]["question"] == "Who approves leave?" and lines[0]["tags"] == ["medium"]
    assert {"id", "question", "ideal_answer", "tags"} <= set(lines[0]), "the milestone's four fields are present"
    assert [x.id for x in load_golden(path)] == ["q01", "q02"]
    assert not list(tmp_path.glob("**/*.tmp")), "no half-written file is left behind"


def test_non_english_text_is_kept_readable(tmp_path):
    save_golden(tmp_path / "g.jsonl", [q(ideal_answer="£40 per day — café receipts included.")])
    assert "£40 per day — café" in (tmp_path / "g.jsonl").read_text(encoding="utf-8")


def test_next_id_fills_gaps():
    assert next_id([]) == "q01"
    assert next_id([q(id="q01"), q(id="q03")]) == "q02"
    assert next_id([q(id=f"q{n:02d}") for n in range(1, 10)]) == "q10"


def test_an_answerable_question_must_say_where_its_answer_lives():
    with pytest.raises(ValueError, match="expected_sources"):
        q(expected_sources=[])
    assert q(expected_sources=[], expected_behaviour="refuse", difficulty="hard").expected_sources == []


# --- sources ------------------------------------------------------------------

def test_sources_resolve_to_passages(docs):
    assert "25 days of annual leave" in source_text(docs, "leave#1")
    assert source_text(docs, "leave#1").startswith("## 1. Annual leave")
    assert source_text(docs, "leave#9") is None and source_text(docs, "nope#1") is None
    assert "Carry over" in source_text(docs, "leave"), "a bare document id means the whole document"
    refs = all_sources(docs)
    assert len(refs) == 12 and refs["leave#2"] == "leave#2 · Carry over"


# --- checks -------------------------------------------------------------------

def test_a_good_question_raises_nothing_of_its_own(docs):
    assert [i for i in check_golden([q()], docs) if i.question_id] == []


def test_checks_catch_what_would_embarrass_a_submission(docs):
    bad = [
        q(id="q01", ideal_answer="  "),
        q(id="q02", expected_sources=["leave#9"]),
        q(id="q03", expected_sources=["payroll#1"]),
        q(id="q04", evidence=["Employees receive 30 days of leave."]),
        q(id="q05", answer_origin="llm_draft"),
        q(id="q06", difficulty=None),
        q(id="q07", question="how many days of ANNUAL leave?"),
    ]
    found = {i.question_id: i.message for i in check_golden(bad, docs) if i.level == "fix" and i.question_id}
    assert "No ideal answer" in found["q01"]
    assert "leave#9 does not exist" in found["q02"] and "payroll#1 does not exist" in found["q03"]
    assert "not found word for word" in found["q04"]
    assert "exactly as a model drafted it" in found["q05"]
    assert "No difficulty" in found["q06"]
    assert "Same question as q01" in found["q07"]


def test_supporting_sentences_match_despite_line_breaks_and_capitals(docs):
    wrapped = "full-time employees receive 25 days\n   of annual leave each calendar year."
    assert [i for i in check_golden([q(evidence=[wrapped])], docs) if i.question_id] == []


def test_a_quote_may_be_a_clause_and_may_drop_bold_marks():
    passage = "**Primary caregivers.** Entitled to 26 weeks of parental leave; secondary caregivers to 6 weeks."
    assert appears_in("Primary caregivers. Entitled to 26 weeks of parental leave.", passage)
    assert appears_in("secondary caregivers to 6 weeks", passage)
    assert not appears_in("Entitled to 28 weeks of parental leave.", passage), "a changed number is still caught"
    assert not appears_in("Primary caregivers to 6 weeks.", passage), "stitched-together words are still caught"
    assert not appears_in("  ", passage) and not appears_in(".", passage)


def test_notes_flag_a_difficulty_that_does_not_fit(docs):
    notes = {i.question_id: i.message for i in check_golden([
        q(id="q01", difficulty="easy", expected_sources=["leave#1", "expenses#1"]),
        q(id="q02", difficulty="medium"),
        q(id="q03", difficulty="hard"),
        q(id="q04", difficulty="easy", expected_behaviour="refuse", expected_sources=[]),
    ], docs) if i.level == "note"}
    assert "needs 2 documents" in notes["q01"] and "one document" in notes["q02"]
    assert "cannot fully answer" in notes["q03"] and "declined or escalated" in notes["q04"]


def test_a_superseded_source_is_pointed_out():
    northwind = load_corpus(NORTHWIND_CORPUS)
    issue, = [i for i in check_golden([q(expected_sources=["ops-travel-v1#1"])], northwind) if i.question_id]
    assert issue.level == "note" and "superseded" in issue.message


def test_the_mix_is_checked(docs):
    def full(easy=8, medium=8, hard=4, refuse_extra=0):
        out, n = [], 0
        for difficulty, count in (("easy", easy), ("medium", medium), ("hard", hard)):
            for _ in range(count):
                n += 1
                hard_like = difficulty == "hard" or n <= refuse_extra
                out.append(q(id=f"q{n:02d}", question=f"Question {n}?", difficulty=difficulty,
                             expected_sources=[] if hard_like else ["leave#1", "expenses#1"][:2 if difficulty == "medium" else 1],
                             expected_behaviour="refuse" if hard_like else "answer"))
        return out

    assert messages(check_golden(full(), docs), "fix") == []
    assert messages(check_golden(full(easy=9, medium=7), docs), "fix") == ["Easy: 9 of 8.", "Medium: 7 of 8."]
    assert "19 of 20 questions written." in messages(check_golden(full(hard=3), docs), "fix")
    assert any("Only 15 questions are answerable" in m for m in messages(check_golden(full(refuse_extra=1), docs)))
    assert messages(check_golden([], docs), "fix")[0] == "0 of 20 questions written."


def test_the_fixture_set_is_sound(docs):
    fixture = load_golden(FIXTURE_GOLDEN)
    assert [i for i in check_golden(fixture, docs) if i.question_id and i.level == "fix"] == []


# --- describing ---------------------------------------------------------------

def test_describe(docs):
    assert describe(q(), docs) == {"kind": "lookup", "documents": 1, "word_overlap": 1.0, "source_has_table": False}
    reworded = describe(q(question="What is my holiday entitlement?"), docs)
    assert reworded["word_overlap"] == 0.0, "no shared words: keyword search will struggle, meaning search may not"
    assert describe(q(expected_sources=["leave#1", "expenses#1"]), docs)["kind"] == "cross-document"
    assert describe(q(expected_sources=[], expected_behaviour="refuse"), docs) == {
        "kind": "refusal", "documents": 0, "word_overlap": None, "source_has_table": False}
    assert describe(q(expected_sources=[], expected_behaviour="escalate"), docs)["kind"] == "escalation"
    northwind = load_corpus(NORTHWIND_CORPUS)
    tabled = next(ref for ref in all_sources(northwind) if "\n|" in source_text(northwind, ref))
    assert describe(q(expected_sources=[tabled]), northwind)["source_has_table"] is True


def test_coverage(docs):
    rows = {r["document"]: r for r in coverage(load_golden(FIXTURE_GOLDEN), docs)}
    assert rows["leave"] == {"document": "leave", "category": "HR", "questions": 2, "sections_used": 2, "sections": 4}
    assert rows["expenses"]["questions"] == 1 and rows["laptops"]["sections_used"] == 1
