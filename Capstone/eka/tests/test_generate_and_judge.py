"""The real answerer and the real judge, tested without calling a model.

ScriptedChat stands in for the chat client: it returns the replies it was
given, one after another, and remembers what it was asked.
"""
import json

import pytest
from pydantic import ValidationError

from src.eval.golden import load_golden
from src.eval.judge import RubricSettings, judge_rubric
from src.eval.kpi import snapshot
from src.pipeline.calls import CallRecorder, FakeClock
from src.rag.generate import ABSTAIN_MESSAGE, GroundedSettings, generate_grounded
from src.rag.types import Chunk, Generation, Hit
from src.workbench.config import StageChoice, live_config
from src.workbench.runner import run_pipeline
from tests.conftest import FIXTURE_CORPUS, FIXTURE_GOLDEN
from tests.test_embeddings import ScriptedOpenAI


class ScriptedChat:
    def __init__(self, *replies: str) -> None:
        self.replies = list(replies)
        self.asked: list[dict] = []

    def chat(self, model, system, user, *, json_mode=False, temperature=0.0):
        self.asked.append({"model": model, "system": system, "user": user,
                           "json_mode": json_mode, "temperature": temperature})
        tokens_in, tokens_out = 500, 50
        return self.replies.pop(0), tokens_in, tokens_out


def scores(faithfulness: int, relevance: int, completeness: int) -> str:
    """A judge model's reply."""
    return json.dumps({"faithfulness": faithfulness, "relevance": relevance,
                       "completeness": completeness, "reasoning": "As scripted."})


def hit(section: str, text: str, score: float, rank: int) -> Hit:
    chunk = Chunk(chunk_id=f"leave:c{rank}", doc_id="leave", text=text, start=0, end=len(text),
                  section_ids=[section])
    return Hit(chunk=chunk, score=score, rank=rank)


TWO_HITS = [
    hit("1", "Full-time employees receive 25 days of annual leave.", score=0.8, rank=1),
    hit("2", "Up to 5 unused days may be carried over.", score=0.5, rank=2),
]


@pytest.fixture
def questions():
    """The fixture golden set by id: f1 should be answered, f5 should be declined."""
    return {question.id: question for question in load_golden(FIXTURE_GOLDEN)}


def use(monkeypatch, chat: ScriptedChat) -> ScriptedChat:
    """Make the answerer and the judge talk to `chat` instead of a real model."""
    monkeypatch.setattr("src.rag.generate.chat_client_for", lambda model_name: chat)
    monkeypatch.setattr("src.eval.judge.chat_client_for", lambda model_name: chat)
    return chat


# ─── The answerer ───────────────────────────────────────────────────────────

def test_the_answer_cites_the_places_its_excerpts_came_from(monkeypatch):
    chat = use(monkeypatch, ScriptedChat("You get 25 days [1]. You can carry over 5 days [2] [7]."))
    recorder = CallRecorder(FakeClock())

    answer = generate_grounded("How much leave do I get?", TWO_HITS, GroundedSettings(), recorder)

    # "[7]" points at no excerpt: a made-up citation is removed.
    assert answer.content == "You get 25 days [leave#1]. You can carry over 5 days [leave#2]."
    assert answer.sources == ["leave#1", "leave#2"]
    assert not answer.abstained and answer.confidence == 0.8

    (asked,) = chat.asked
    assert asked["model"] == "gpt-4o-mini" and asked["temperature"] == 0.0
    assert "Use ONLY the numbered excerpts" in asked["system"] and ABSTAIN_MESSAGE in asked["system"]
    assert "[1] (from leave#1)\nFull-time employees receive 25 days" in asked["user"]
    assert asked["user"].endswith("Question: How much leave do I get?")

    (call,) = recorder.calls
    assert (call.stage, call.model, call.tokens_in, call.tokens_out) == ("generate", "gpt-4o-mini", 500, 50)
    assert call.cost_usd == pytest.approx((500 * 0.15 + 50 * 0.60) / 1_000_000)


def test_a_weak_best_chunk_is_declined_without_asking_the_model(monkeypatch):
    chat = use(monkeypatch, ScriptedChat())
    recorder = CallRecorder(FakeClock())
    weak = [hit("1", "Something unrelated.", score=0.29, rank=1)]

    for hits in (weak, []):
        answer = generate_grounded("What is the dress code?", hits, GroundedSettings(), recorder)
        assert answer.abstained and answer.content == ABSTAIN_MESSAGE and answer.sources == []

    assert chat.asked == [] and recorder.calls == [], "the model was not asked, so nothing was paid"

    lower_bar = GroundedSettings(abstain_below=0.2)
    chat.replies.append("It is formal [1].")
    assert not generate_grounded("What is the dress code?", weak, lower_bar, recorder).abstained


def test_a_model_that_says_it_does_not_know_has_declined(monkeypatch):
    use(monkeypatch, ScriptedChat("I don't know based on the provided documents. Sorry! [1]"))

    answer = generate_grounded("Can I take a sabbatical?", TWO_HITS, GroundedSettings(),
                               CallRecorder(FakeClock()))

    assert answer.abstained and answer.content == ABSTAIN_MESSAGE
    assert answer.sources == [], "a declined answer cites nothing"


def test_a_model_that_models_yaml_does_not_list_is_refused():
    for settings_class in (GroundedSettings, RubricSettings):
        with pytest.raises(ValidationError, match="not listed in models.yaml"):
            settings_class(model="no-such-model")
    assert GroundedSettings().model == "gpt-4o-mini" and RubricSettings().model == "gpt-4o"


# ─── The judge ──────────────────────────────────────────────────────────────

def answered(content: str) -> Generation:
    return Generation(content=content, sources=["leave#1"], confidence=0.8, abstained=False)


DECLINED = Generation(content=ABSTAIN_MESSAGE, sources=[], confidence=0.1, abstained=True)


def test_the_judge_scores_three_dimensions_and_applies_the_success_rule(monkeypatch, questions):
    chat = use(monkeypatch, ScriptedChat(scores(4, 3, 3), scores(4, 4, 2), scores(2, 4, 4)))
    recorder = CallRecorder(FakeClock())

    def judge(content: str):
        return judge_rubric(questions["f1"], answered(content), TWO_HITS, RubricSettings(), recorder)

    good = judge("Full-time employees receive 25 days [leave#1].")
    assert (good.faithfulness, good.relevance, good.completeness) == (1.0, 0.667, 0.667)
    assert good.grounded and good.correct and not good.proxy and good.reasoning == "As scripted."

    incomplete = judge("Employees receive leave [leave#1].")
    assert incomplete.grounded and not incomplete.correct, "completeness 2 is not enough"

    unsupported = judge("Full-time employees receive 25 days, and 30 after five years.")
    assert not unsupported.grounded and not unsupported.correct, \
        "complete but not supported by the excerpts: not a success"

    asked = chat.asked[0]
    assert asked["model"] == "gpt-4o" and asked["json_mode"] and asked["temperature"] == 0.0
    for part in ("FAITHFULNESS", "RELEVANCE", "COMPLETENESS"):
        assert part in asked["system"]
    assert f"IDEAL ANSWER:\n{questions['f1'].ideal_answer}" in asked["user"]
    assert "RETRIEVED EXCERPTS:\n[1] (from leave#1)" in asked["user"]
    assert "CANDIDATE ANSWER:\nFull-time employees receive 25 days [leave#1]." in asked["user"]
    assert [call.stage for call in recorder.calls] == ["judge"] * 3


def test_declining_is_marked_by_rule_without_asking_the_judge(monkeypatch, questions):
    chat = use(monkeypatch, ScriptedChat(scores(4, 4, 4)))
    recorder = CallRecorder(FakeClock())

    def judge(question, generation):
        return judge_rubric(question, generation, TWO_HITS, RubricSettings(), recorder)

    assert not judge(questions["f1"], DECLINED).correct, "declining an answerable question is wrong"
    assert judge(questions["f5"], DECLINED).correct, "declining an unanswerable question is right"
    assert chat.asked == [] and recorder.calls == [], "no judge call for a declined answer"

    made_up = judge(questions["f5"], answered("The dress code is formal."))
    assert not made_up.correct, "answering what should be declined is wrong, whatever the scores"
    assert len(chat.asked) == 1


def test_a_reply_the_judge_garbled_is_asked_for_again(monkeypatch, questions):
    use(monkeypatch, ScriptedChat("not json at all", '{"faithfulness": 9}', scores(3, 3, 3)))
    recorder = CallRecorder(FakeClock())

    score = judge_rubric(questions["f1"], answered("25 days [leave#1]."), TWO_HITS,
                         RubricSettings(), recorder)

    assert score.correct
    (call,) = recorder.calls
    assert call.retries == 2, "two unreadable replies, then a readable one"


# ─── A whole run with real methods at every model stage ─────────────────────

class AnswersAndJudges:
    """One scripted chat for a whole run: it answers a question, and it scores an answer."""

    def __init__(self, judge_reply: str) -> None:
        self.judge_reply = judge_reply

    def chat(self, model, system, user, *, json_mode=False, temperature=0.0):
        if json_mode:
            return self.judge_reply, 700, 100           # the judge
        return "The documents say so [1].", 500, 50     # the answerer


def all_real(**changes) -> object:
    # The scripted embedder's scores mean nothing, so nothing is declined on its score.
    never_decline = StageChoice(method="grounded", settings={"abstain_below": 0})
    return live_config(generate=never_decline, **changes)


def test_a_run_with_real_methods_everywhere_is_a_live_run(monkeypatch):
    embedder = ScriptedOpenAI()
    monkeypatch.setattr("src.rag.embeddings.openai_client", lambda: embedder)
    use(monkeypatch, AnswersAndJudges(scores(4, 4, 4)))

    record = run_pipeline(all_real(), FIXTURE_CORPUS, FIXTURE_GOLDEN, "live")

    manifest = record.manifest
    assert manifest.mode == "live" and manifest.clock == "real"
    assert manifest.models == ["gpt-4o", "gpt-4o-mini", "text-embedding-3-small"]
    for result in record.results:
        stages = [call.stage for call in record.calls if call.question_id == result.question_id]
        assert stages == ["embed", "generate", "judge"]
        assert result.cost_judge_usd == pytest.approx((700 * 2.50 + 100 * 10.00) / 1_000_000)
        assert result.judge.proxy is False

    # Four answerable questions marked correct; f5 was answered though it should be declined.
    assert record.kpis["task_success_rate"] == pytest.approx(0.8)
    assert record.kpis["grounded_response_rate"] == 1.0

    by_label = {row.label: row for row in snapshot(record)}
    assert by_label["Task success rate"].how_measured == "gpt-4o judge vs ideal answer"
    assert by_label["Latency P50 / P95"].how_measured == "Wall time per question"


def test_a_judge_that_keeps_failing_is_written_down_and_the_run_goes_on(monkeypatch):
    embedder = ScriptedOpenAI()
    monkeypatch.setattr("src.rag.embeddings.openai_client", lambda: embedder)
    use(monkeypatch, AnswersAndJudges("never json"))
    monkeypatch.setattr("src.pipeline.calls.RealClock.sleep", lambda self, seconds: None)   # no waiting

    record = run_pipeline(all_real(), FIXTURE_CORPUS, FIXTURE_GOLDEN, "judge-down")

    assert len(record.results) == 5, "every question has its record"
    for result in record.results:
        assert result.answer and result.judge is None and not result.correct
        assert result.error.startswith("judge: TransientError")
    assert record.kpis["task_success_rate"] == 0.0
