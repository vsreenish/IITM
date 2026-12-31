"""generate.py — Step 6 of the pipeline: write the answer from the retrieved chunks.

Every generator is one function with the same shape:

    generate(question, hits, settings, recorder)  →  Generation

This file holds:

    ABSTAIN_MESSAGE, to_answer    what every generator shares
    generate_grounded             a chat model answers from the chunks and cites them

The offline stand-in generator is in src/workbench/fakes.py.

generate_grounded follows the Week 12 mini project (grounded question answering):

    Step 1  decline, without asking the model, when the best chunk scores too low
    Step 2  show the model the chunks as numbered excerpts and ask the question
    Step 3  if the model says it does not know, that is a declined answer
    Step 4  check the [n] citations against the excerpts that were really shown
"""
from __future__ import annotations

import re

from pydantic import Field, field_validator

from src.pipeline.calls import CallRecorder, ModelCall
from src.pipeline.llm import chat_client_for, check_model_is_listed
from src.pipeline.models import Answer
from src.rag.types import Generation, Hit, Settings

ABSTAIN_MESSAGE = "I don't know based on the provided documents."

# The Week 12 prompt, with its first sentence changed to this assistant's subject.
SYSTEM_PROMPT = f"""You answer employees' questions about their company's policies and procedures.
Use ONLY the numbered excerpts provided below. After each claim, cite the excerpt it
came from using its number in square brackets, e.g. [1]. If the excerpts do not contain
the answer, reply with exactly: "{ABSTAIN_MESSAGE}" Do not
use any outside knowledge."""

CITATION = re.compile(r"\[(\d+)\]")         # a citation in the model's reply, such as "[2]"


# ─── What every generator shares ────────────────────────────────────────────

def to_answer(generation: Generation, calls: list[ModelCall]) -> Answer:
    """Shape a generation into the locked six-field API answer.

    `calls` are the model calls that were made to produce it; their cost and
    retries are added up.
    """
    total_cost = sum(call.cost_usd for call in calls)
    total_retries = sum(call.retries for call in calls)

    confidence = generation.confidence
    confidence = max(0.0, min(1.0, confidence))     # keep it between 0 and 1

    return Answer(
        content=generation.content,
        cost_usd=total_cost,
        retries=total_retries,
        confidence=confidence,
        sources=generation.sources,
    )


# ─── A chat model answers from the chunks ───────────────────────────────────

class GroundedSettings(Settings):
    model: str = "gpt-4o-mini"                          # a chat model listed in models.yaml
    abstain_below: float = Field(0.30, ge=0, le=1)      # decline when the best chunk scores less
    temperature: float = Field(0.0, ge=0, le=2)         # 0 = the most likely wording every time

    @field_validator("model")
    @classmethod
    def model_must_be_listed(cls, name: str) -> str:
        return check_model_is_listed(name)


def generate_grounded(question: str, hits: list[Hit], settings: GroundedSettings,
                      recorder: CallRecorder) -> Generation:
    """Answer from the retrieved chunks only, citing them, or decline."""
    best_score = hits[0].score if hits else 0.0
    confidence = max(0.0, min(1.0, best_score))

    declined = Generation(content=ABSTAIN_MESSAGE, sources=[], confidence=confidence,
                          abstained=True)

    # Step 1: with nothing good enough to answer from, decline. The model is not asked.
    if not hits or best_score < settings.abstain_below:
        return declined

    # Step 2: ask the model.
    client = chat_client_for(settings.model)
    user_message = f"Excerpts:\n{numbered_excerpts(hits)}\n\nQuestion: {question}"

    def write_the_answer():
        return client.chat(settings.model, SYSTEM_PROMPT, user_message,
                           temperature=settings.temperature)

    reply = recorder.call_model("generate", settings.model, write_the_answer).strip()

    # Step 3: the model may decline in a sentence of its own. That is still a declined answer.
    if not reply or ABSTAIN_MESSAGE.lower() in reply.lower():
        return declined

    # Step 4: keep only the citations that point at an excerpt that was shown.
    sources = []
    for number in cited_numbers(reply, how_many_excerpts=len(hits)):
        for reference in hits[number - 1].chunk.source_refs:
            if reference not in sources:
                sources.append(reference)

    return Generation(
        content=with_references(reply, hits),
        sources=sources,
        confidence=confidence,
        abstained=False,
    )


def numbered_excerpts(hits: list[Hit]) -> str:
    """The chunks as the prompt shows them:

        [1] (from leave#1)
        Full-time employees receive 25 days of annual leave ...

        [2] (from leave#2)
        ...
    """
    blocks = []
    for number, hit in enumerate(hits, start=1):
        where_from = ", ".join(hit.chunk.source_refs)
        blocks.append(f"[{number}] (from {where_from})\n{hit.chunk.text}")
    return "\n\n".join(blocks)


def cited_numbers(reply: str, how_many_excerpts: int) -> list[int]:
    """The excerpt numbers the reply cites, each once, in the order they first appear.

    A number with no excerpt behind it (a made-up citation) is left out.
    """
    numbers = []
    for found in CITATION.findall(reply):
        number = int(found)
        if 1 <= number <= how_many_excerpts and number not in numbers:
            numbers.append(number)
    return numbers


def with_references(reply: str, hits: list[Hit]) -> str:
    """The reply with each "[2]" replaced by the place it points to, such as "[leave#2]".

    An excerpt number means nothing outside the prompt, so the answer names the
    document and section instead. A made-up citation is removed.
    """
    def reference_for(citation: re.Match) -> str:
        number = int(citation.group(1))
        if not 1 <= number <= len(hits):
            return ""
        return "[" + ", ".join(hits[number - 1].chunk.source_refs) + "]"

    replaced = CITATION.sub(reference_for, reply)
    return re.sub(r" +([.,;])", r"\1", replaced).strip()    # no space left before a full stop
