"""judge.py — a chat model marks each answer (the "LLM as judge").

Every judge is one function with the same shape:

    judge(question, generation, hits, settings, recorder)  →  JudgeScore

The offline stand-in judge is in src/workbench/fakes.py. This file holds the
real one, judge_rubric. It scores an answer on the three dimensions the
Milestone 2 brief names, each from 1 to 4:

    faithfulness    is every claim supported by the retrieved excerpts?
    relevance       does the answer address the question?
    completeness    does it contain the facts of your ideal answer?

The prompt has the shape of the course's Week 11 judge: a rubric that says what
each score from 1 to 4 means, then the question, the ideal answer and the
candidate answer. The retrieved excerpts are added, because faithfulness can
only be judged against them.

Two things are decided by rule, not by the model:

    a declined answer    is right exactly when the question should be declined;
                         the model is not asked
    "correct"            completeness 3 or more AND faithfulness 3 or more, the
                         Week 11 rule (accuracy >= 3 and groundedness >= 3)
"""
from __future__ import annotations

import json

from pydantic import BaseModel, Field, ValidationError, field_validator

from src.eval.golden import GoldenQuestion
from src.pipeline.calls import CallRecorder, TransientError
from src.pipeline.llm import chat_client_for, check_model_is_listed
from src.rag.generate import numbered_excerpts
from src.rag.types import Generation, Hit, JudgeScore, Settings

GOOD_ENOUGH = 3         # a score of 3 or 4 passes; 1 or 2 does not

RUBRIC_PROMPT = """\
You are a senior evaluator for an Enterprise Knowledge Assistant — a service that
answers employees' questions about company policies, processes and documents.

You rate each candidate answer on three dimensions, each on a 1-4 scale.
Text in square brackets in the candidate answer, such as [leave#2], is a citation.

FAITHFULNESS — Is every claim in the answer supported by the retrieved excerpts?
  1 — Hallucinates. States facts that are not in the excerpts.
  2 — Mostly supported, but adds 1-2 claims the excerpts do not support.
  3 — Supported. Every claim traces to the excerpts. May lack citations.
  4 — Supported and explicit. Every claim traces clearly to an excerpt and is cited.

RELEVANCE — Does the answer address the question that was asked?
  1 — Off topic. Answers a different question, or does not answer.
  2 — Partly relevant. Touches the question but is mostly about something else.
  3 — Relevant. Answers the question, with some material that was not asked for.
  4 — Relevant and focused. Answers exactly what was asked.

COMPLETENESS — Does the answer contain the facts of the ideal answer?
  1 — Wrong or empty. Contradicts the ideal answer, or misses its main fact.
  2 — Partial. Some facts right; a critical detail is wrong or missing.
  3 — Complete. All stated facts agree with the ideal answer; minor omissions acceptable.
  4 — Complete in full. Captures every fact in the ideal answer.

Reply with one JSON object and nothing else:
{"faithfulness": 1-4, "relevance": 1-4, "completeness": 1-4, "reasoning": "..."}
The reasoning should be 2-4 sentences naming what is strong and what is weak.
"""


class RubricSettings(Settings):
    model: str = "gpt-4o"           # a chat model listed in models.yaml; stronger than the answerer

    @field_validator("model")
    @classmethod
    def model_must_be_listed(cls, name: str) -> str:
        return check_model_is_listed(name)


class RubricScores(BaseModel):
    """What the judge model must send back."""
    faithfulness: int = Field(ge=1, le=4)
    relevance: int = Field(ge=1, le=4)
    completeness: int = Field(ge=1, le=4)
    reasoning: str = Field(min_length=1)


def judge_rubric(question: GoldenQuestion, generation: Generation, hits: list[Hit],
                 settings: RubricSettings, recorder: CallRecorder) -> JudgeScore:
    """Mark one answer. A declined answer is marked by rule; any other is sent to the judge model."""
    should_be_answered = question.expected_behaviour == "answer"

    # Rule 1: declining is right exactly when the question should not be answered.
    if generation.abstained:
        return JudgeScore(
            faithfulness=1.0,
            relevance=0.0,
            completeness=0.0,
            grounded=True,
            correct=not should_be_answered,
            reasoning="Declined to answer; correct only when the question should not be answered.",
        )

    # Ask the judge model for the three scores.
    client = chat_client_for(settings.model)
    user_message = (
        f"QUESTION:\n{question.question}\n\n"
        f"IDEAL ANSWER:\n{question.ideal_answer}\n\n"
        f"RETRIEVED EXCERPTS:\n{numbered_excerpts(hits)}\n\n"
        f"CANDIDATE ANSWER:\n{generation.content}\n\n"
        "Rate the candidate answer."
    )

    def score_the_answer():
        reply, tokens_in, tokens_out = client.chat(settings.model, RUBRIC_PROMPT, user_message,
                                                   json_mode=True, temperature=0.0)
        try:
            scores = RubricScores.model_validate(json.loads(reply))
        except (json.JSONDecodeError, ValidationError) as error:
            # A reply that cannot be read is worth one more try.
            raise TransientError(f"The judge's reply could not be read: {error}") from error
        return scores, tokens_in, tokens_out

    scores = recorder.call_model("judge", settings.model, score_the_answer)

    # Rule 2: what counts as grounded, and what counts as correct.
    grounded = scores.faithfulness >= GOOD_ENOUGH
    complete = scores.completeness >= GOOD_ENOUGH
    correct = should_be_answered and complete and grounded

    return JudgeScore(
        faithfulness=from_0_to_1(scores.faithfulness),
        relevance=from_0_to_1(scores.relevance),
        completeness=from_0_to_1(scores.completeness),
        grounded=grounded,
        correct=correct,
        reasoning=scores.reasoning,
    )


def from_0_to_1(score: int) -> float:
    """A 1-4 score on the 0-to-1 scale every judge reports in: 1 → 0, 2 → 0.33, 3 → 0.67, 4 → 1."""
    return round((score - 1) / 3, 3)
