"""The Question helper's engine: drafting questions with answers, and checking the drafts.

No real model is called. ScriptedChat stands in for one: it returns the reply
it was given, and remembers what it was asked.
"""
import json

import pytest

from src.eval.golden import GoldenQuestion, check_golden, source_text
from src.eval.question_helper import (
    STAND_IN,
    DraftSet,
    build_prompt,
    draft_live,
    draft_offline,
    drafts_path,
    load_drafts,
    save_drafts,
    share_out,
)
from src.ingest.loaders import load_corpus
from src.pipeline.calls import CallRecorder, FakeClock, TransientError
from src.pipeline.llm import load_models
from tests.conftest import FIXTURE_CORPUS


@pytest.fixture(scope="module")
def documents():
    return load_corpus(FIXTURE_CORPUS)


def passages(documents, *refs):
    """{"leave#1": the text of that section, ...}"""
    return {ref: source_text(documents, ref) for ref in refs}


class ScriptedChat:
    """Stands in for a model: returns what it is told to and remembers what it was asked."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def chat(self, model, system, user, *, json_mode=False, temperature=0.0):
        self.seen.append({"model": model, "system": system, "user": user, "json_mode": json_mode})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        reply_text = reply if isinstance(reply, str) else json.dumps(reply)
        return reply_text, 900, 120


# ─── How many drafts of each difficulty ─────────────────────────────────────

def test_drafts_are_shared_between_the_difficulties_in_turn():
    assert share_out(5, ["easy", "medium", "hard"]) == {"easy": 2, "medium": 2, "hard": 1}
    # Always in the order easy, medium, hard.
    assert share_out(3, ["hard", "easy"]) == {"easy": 2, "hard": 1}
    assert share_out(4, ["medium"]) == {"medium": 4}
    assert share_out(4, []) == {}


# ─── The offline stand-in ───────────────────────────────────────────────────

def test_stand_in_drafts_carry_a_question_an_answer_and_a_real_quote(documents):
    drafts = draft_offline(passages(documents, "leave#1", "expenses#1"), how_many=2)

    # Spread across the passages.
    assert [draft.sources for draft in drafts] == [["leave#1"], ["expenses#1"]]
    for draft in drafts:
        assert draft.made_by == STAND_IN and draft.difficulty == "easy"
        assert "___" in draft.question
        assert draft.ideal_answer == draft.evidence[0]
        assert draft.evidence[0] in source_text(documents, draft.sources[0])
        assert draft.quote_check == "found"


def test_stand_in_is_repeatable_and_finds_nothing_without_numbers(documents):
    given = passages(documents, "leave#1")
    assert draft_offline(given, 5) == draft_offline(given, 5)
    assert draft_offline({"x#1": "## 1. Nothing\n\nNo figures here at all."}, 3) == []


# ─── A live model: its reply is checked, not trusted ────────────────────────

LEAVE_QUOTE = "Full-time employees receive 25 days of annual leave each calendar year."
APPROVAL_QUOTE = "Leave requests must be approved by the line manager before any travel is booked."
MEALS_QUOTE = "The meal allowance when travelling is 40 pounds per day."

A_REPLY = {"drafts": [
    # 1. A good easy draft. The model calls it medium; one document means easy.
    {"question": "How much holiday do I get?", "ideal_answer": "25 days a year.",
     "sources": ["leave#1"], "evidence": [LEAVE_QUOTE], "difficulty": "medium"},
    # 2. The quote is invented.
    {"question": "Can I claim wine with dinner?", "ideal_answer": "No.",
     "sources": ["expenses#1"], "evidence": ["Wine is not covered."], "difficulty": "easy"},
    # 3. Its only source was never sent to the model: dropped.
    {"question": "What about pensions?", "ideal_answer": "x",
     "sources": ["pensions#4"], "evidence": ["x"]},
    # 4. No question: dropped.
    {"question": "  ", "ideal_answer": "x", "sources": ["leave#1"], "evidence": ["x"]},
    # 5. Two documents, and one source that was never sent.
    {"question": "Holiday approval and meal limit?",
     "ideal_answer": "The line manager; 40 pounds a day.",
     "sources": ["leave#1", "expenses#1", "made-up#1"], "evidence": [APPROVAL_QUOTE, MEALS_QUOTE]},
    # 6. A question the documents do not answer.
    {"question": "Is there a sabbatical scheme?", "ideal_answer": "The documents do not say.",
     "sources": [], "evidence": [], "difficulty": "hard", "behaviour": "escalate"},
    # 7. Already in the golden set: dropped.
    {"question": "How many days of ANNUAL leave?", "ideal_answer": "25.",
     "sources": ["leave#1"], "evidence": [LEAVE_QUOTE]},
]}


def test_a_models_drafts_are_checked_before_they_are_shown(documents):
    given = passages(documents, "leave#1", "expenses#1")
    client = ScriptedChat(A_REPLY)
    recorder = CallRecorder(FakeClock())
    wanted = {"easy": 5}

    drafts = draft_live(given, wanted, client, recorder, "gpt-4o-mini",
                        already_written=["How many days of annual leave?"])

    assert [draft.question for draft in drafts] == [
        "How much holiday do I get?",
        "Can I claim wine with dinner?",
        "Holiday approval and meal limit?",
        "Is there a sabbatical scheme?",
    ]
    assert [draft.ideal_answer for draft in drafts][:2] == ["25 days a year.", "No."]
    assert [draft.quote_check for draft in drafts] == ["found", "not found", "found", "none"]
    assert [draft.difficulty for draft in drafts] == ["easy", "easy", "medium", "hard"], \
        "difficulty follows the documents needed, whatever the model said"
    assert [draft.behaviour for draft in drafts] == ["answer", "answer", "answer", "escalate"]
    assert drafts[2].sources == ["leave#1", "expenses#1"], "a source that was not sent is dropped"
    assert all(draft.made_by == "gpt-4o-mini" for draft in drafts)


def test_one_request_is_sent_for_each_difficulty(documents):
    given = passages(documents, "leave#1", "expenses#1")
    easy_reply = {"drafts": [{"question": "How much holiday do I get?", "ideal_answer": "25 days.",
                              "sources": ["leave#1"], "evidence": [LEAVE_QUOTE]}]}
    medium_reply = {"drafts": [{"question": "Holiday approval and meal limit?", "ideal_answer": "x",
                                "sources": ["leave#1", "expenses#1"], "evidence": [MEALS_QUOTE]}]}
    client = ScriptedChat(easy_reply, medium_reply)
    recorder = CallRecorder(FakeClock())

    drafts = draft_live(given, {"easy": 2, "medium": 1, "hard": 0}, client, recorder, "gpt-4o-mini",
                        already_written=["How many days of annual leave?"])

    assert [draft.difficulty for draft in drafts] == ["easy", "medium"]
    first, second = client.seen
    assert first["json_mode"] and '"ideal_answer"' in first["system"]
    assert "Write 2 easy drafts." in first["user"]
    assert "Already written:\n- How many days of annual leave?" in first["user"]
    assert '<passage id="leave#1">' in first["user"]
    assert '<passage id="expenses#1">' in first["user"]

    assert "Write 1 medium drafts." in second["user"]
    # A medium request names the documents, and avoids the drafts of the request before it.
    assert "these documents: expenses, leave" in second["user"]
    assert "- How much holiday do I get?" in second["user"]
    assert "(none yet)" in build_prompt(given, "easy", 1, already_written=[])

    # Each call is recorded and priced like every other model call.
    assert len(recorder.calls) == 2
    call = recorder.calls[0]
    assert (call.stage, call.model) == ("draft", "gpt-4o-mini")
    assert (call.tokens_in, call.tokens_out) == (900, 120)
    assert call.cost_usd == pytest.approx((900 * 0.15 + 120 * 0.60) / 1_000_000)


def test_no_more_drafts_are_kept_than_were_asked_for(documents):
    given = passages(documents, "leave#1", "expenses#1")
    client = ScriptedChat(A_REPLY)
    drafts = draft_live(given, {"easy": 2}, client, CallRecorder(FakeClock()), "gpt-4o-mini")
    assert len(drafts) == 2


def test_when_the_model_fails(documents):
    given = passages(documents, "leave#1")
    wanted = {"easy": 3}

    # A rate limit is tried again, and the retry is counted.
    recorder = CallRecorder(FakeClock())
    flaky_then_empty = ScriptedChat(TransientError("rate limit"), {"drafts": []})
    assert draft_live(given, wanted, flaky_then_empty, recorder, "gpt-4o-mini") == []
    assert recorder.calls[0].retries == 1

    # A reply that is not JSON is reported in plain words.
    with pytest.raises(ValueError, match="expected JSON"):
        chatty = ScriptedChat("Sure! Here are some questions:")
        draft_live(given, wanted, chatty, CallRecorder(FakeClock()), "gpt-4o-mini")

    # JSON of the wrong shape gives no drafts, not a crash.
    wrong_shape = ScriptedChat({"drafts": "none"},
                               {"drafts": [{"question": "Q?", "sources": "leave#1"}]})
    assert draft_live(given, wanted, wrong_shape, CallRecorder(FakeClock()), "gpt-4o-mini") == []
    assert draft_live(given, wanted, wrong_shape, CallRecorder(FakeClock()), "gpt-4o-mini") == []


# ─── The drafts file ────────────────────────────────────────────────────────

def test_drafts_are_kept_in_a_file_beside_the_golden_set(tmp_path, documents):
    path = drafts_path(tmp_path / "golden_set_full.jsonl")
    assert path.name == "golden_set_full_drafts.json"
    assert load_drafts(path) == DraftSet(), "nothing drafted yet"

    drafts = draft_offline(passages(documents, "leave#1"), 2)
    draft_set = DraftSet(sections=["leave#1"], model=STAND_IN, how_many=2,
                         difficulties=["easy"], drafts=drafts)
    save_drafts(path, draft_set)

    assert load_drafts(path) == draft_set


# ─── What the golden set's checks say about a drafted answer ────────────────

def test_the_checks_list_every_answer_a_model_drafted(documents):
    def question(question_id, text, origin):
        return GoldenQuestion(id=question_id, question=text, ideal_answer="25 days a year.",
                              difficulty="easy", expected_sources=["leave#1"], answer_origin=origin)

    questions = [
        question("q01", "How much holiday?", "human"),
        question("q02", "How much leave?", "llm_draft"),
        question("q03", "How many days off?", "llm_draft_edited"),
    ]
    found = {(issue.question_id, issue.level): issue.message
             for issue in check_golden(questions, documents) if issue.question_id}

    assert "exactly as a model drafted it" in found[("q02", "fix")]
    assert "began as a model's draft" in found[("q03", "note")]
    assert not any(question_id == "q01" for question_id, _ in found)


# ─── The list of models ─────────────────────────────────────────────────────

def test_models_yaml_lists_models_with_a_key_name_and_a_price(tmp_path):
    names = [model.name for model in load_models()]
    assert "gpt-4o-mini" in names and "gpt-4o" in names

    own_file = tmp_path / "models.yaml"
    own_file.write_text("models:\n  - name: no-price-model\n    key: SOME_KEY\n", encoding="utf-8")
    with pytest.raises(ValueError, match="needs price_in and price_out"):
        load_models(own_file)

    own_file.write_text("models:\n  - name: priced-model\n    key: SOME_KEY\n"
                        "    price_in: 1.0\n    price_out: 2.0\n", encoding="utf-8")
    (model,) = load_models(own_file)
    assert model.key == "SOME_KEY" and not model.has_key()
