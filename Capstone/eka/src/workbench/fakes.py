"""fakes.py — offline stand-ins for the three stages that normally call a model.

    embed_fake      stands in for the embedding model
    generate_fake   stands in for the answering model
    judge_fake      stands in for the judge

They follow rules instead of calling a model, so they need no API key, cost
nothing and give the same result every time. They still report tokens, a cost
and a delay, so the whole pipeline (including cost and latency tracking) can be
proven to be wired up correctly before a real model is ever called.

Their numbers prove the wiring. They say nothing about answer quality.
"""
from __future__ import annotations

import hashlib
import random
import re

import numpy as np
from pydantic import Field

from src.eval.golden import GoldenQuestion
from src.pipeline.calls import CallRecorder, TransientError
from src.rag.embeddings import estimate_tokens, normalise
from src.rag.generate import ABSTAIN_MESSAGE
from src.rag.types import Generation, Hit, JudgeScore, Settings
from src.workbench.text import SENTENCE_END, content_words

# A reference in an answer, such as "[leave#1]".
REFERENCE = re.compile(r"\[[^\]]*\]")

# Where one sentence ends: after . ! ? or at a blank line (a heading sits on its own line).
SENTENCE_END_OR_BLANK_LINE = re.compile(SENTENCE_END.pattern + r"|\n\s*\n")


# ─── Stand-in 1: the embedder ───────────────────────────────────────────────

class FakeEmbedSettings(Settings):
    dim: int = Field(512, ge=64, le=4096)         # the length of each vector
    delay_ms: float = Field(5, ge=0)              # how long to pretend the call took


def embed_fake(texts: list[str], settings: FakeEmbedSettings, recorder: CallRecorder) -> np.ndarray:
    """One vector per text. Texts that share words get vectors that point the same way.

    Each word always lands on the same position of the vector (worked out from
    the word itself), where it adds +1 or -1. Two texts with many words in
    common therefore end up with similar vectors.
    """
    def embed_the_texts():
        recorder.clock.sleep(settings.delay_ms / 1000)

        vectors = np.zeros((len(texts), settings.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in content_words(text):
                word_number = int(hashlib.md5(word.encode()).hexdigest(), 16)
                position = word_number % settings.dim
                sign = 1.0 if (word_number >> 64) & 1 else -1.0
                vectors[row, position] += sign

        tokens_in = sum(estimate_tokens(text) for text in texts)
        tokens_out = 0
        return normalise(vectors), tokens_in, tokens_out

    return recorder.call_model("embed", "fake-embed", embed_the_texts)


# ─── Stand-in 2: the answering model ────────────────────────────────────────

class FakeGenerateSettings(Settings):
    abstain_below: float = Field(0.15, ge=0, le=1)    # decline when the best chunk scores less
    delay_ms: float = Field(200, ge=0)                # how long to pretend the call took
    fail_rate: float = Field(0.0, ge=0, le=1)         # share of calls that fail, to test retries
    seed: int = 0                                     # which calls fail: same seed, same failures


def generate_fake(question: str, hits: list[Hit], settings: FakeGenerateSettings,
                  recorder: CallRecorder) -> Generation:
    """Answer with one sentence copied from the best chunk.

    The sentence chosen is the one that shares the most words with the question.
    If nothing was retrieved, or the best chunk scores too low, it declines.
    """
    tries_so_far = 0

    def write_the_answer():
        nonlocal tries_so_far
        tries_so_far += 1
        recorder.clock.sleep(settings.delay_ms / 1000)

        # Fail on purpose now and then, so retries can be tested.
        dice = random.Random(f"{settings.seed}|{question}|{tries_so_far}")
        if dice.random() < settings.fail_rate:
            raise TransientError("injected failure")

        tokens_in = estimate_tokens(question) + sum(estimate_tokens(hit.chunk.text) for hit in hits)

        # Decline when there is nothing good enough to answer from.
        best_score = hits[0].score if hits else 0.0
        if not hits or best_score < settings.abstain_below:
            declined = Generation(
                content=ABSTAIN_MESSAGE,
                sources=[],
                confidence=max(0.0, best_score),
                abstained=True,
            )
            return declined, tokens_in, estimate_tokens(ABSTAIN_MESSAGE)

        # Otherwise copy the sentence of the best chunk that is most like the question.
        best_chunk = hits[0].chunk
        question_words = set(content_words(question))

        sentences = []
        for piece in SENTENCE_END_OR_BLANK_LINE.split(best_chunk.text):
            if piece.strip():
                sentences.append(piece.strip())

        def words_shared_with_the_question(sentence: str) -> int:
            return len(question_words & set(content_words(sentence)))

        best_sentence = max(sentences, key=words_shared_with_the_question)

        references = ", ".join(best_chunk.source_refs)
        content = f"{best_sentence} [{references}]"

        answered = Generation(
            content=content,
            sources=best_chunk.source_refs,
            confidence=min(1.0, best_score),
            abstained=False,
        )
        return answered, tokens_in, estimate_tokens(content)

    return recorder.call_model("generate", "fake-llm", write_the_answer)


# ─── Stand-in 3: the judge ──────────────────────────────────────────────────

class FakeJudgeSettings(Settings):
    # Correct when the answer covers at least this share of the ideal answer's words.
    correct_at: float = Field(0.5, ge=0, le=1)
    # Grounded when at least this share of the answer's words are in the retrieved chunks.
    grounded_at: float = Field(0.8, ge=0, le=1)


def judge_fake(question: GoldenQuestion, generation: Generation, hits: list[Hit],
               settings: FakeJudgeSettings, recorder: CallRecorder) -> JudgeScore:
    """Score an answer by counting shared words.

    A proxy for wiring tests only: it cannot tell a right answer from a wrong
    one that happens to use the same words.

        faithfulness   the share of the answer's words that are in the retrieved chunks
        relevance      the share of the question's words that are in the answer
        completeness   the share of the ideal answer's words that are in the answer
    """
    def score_the_answer():
        answer_without_references = REFERENCE.sub(" ", generation.content)
        answer_words = set(content_words(answer_without_references))
        ideal_words = set(content_words(question.ideal_answer))
        question_words = set(content_words(question.question))

        chunk_words = set()
        for hit in hits:
            chunk_words.update(content_words(hit.chunk.text))

        should_be_answered = question.expected_behaviour == "answer"

        if generation.abstained:
            # Declining is right exactly when the question should not be answered.
            score = JudgeScore(
                faithfulness=1.0,
                relevance=0.0,
                completeness=0.0,
                grounded=True,
                correct=not should_be_answered,
                proxy=True,
                reasoning="Abstained; correct only when the question should not be answered.",
            )
        else:
            faithfulness = share_found(answer_words, chunk_words)
            relevance = share_found(question_words, answer_words)
            completeness = share_found(ideal_words, answer_words)

            score = JudgeScore(
                faithfulness=round(faithfulness, 3),
                relevance=round(relevance, 3),
                completeness=round(completeness, 3),
                grounded=faithfulness >= settings.grounded_at,
                correct=should_be_answered and completeness >= settings.correct_at,
                proxy=True,
                reasoning=(f"Word overlap: {completeness:.0%} of the ideal answer's words "
                           "appear in the answer."),
            )

        tokens_in = estimate_tokens(question.question + question.ideal_answer + generation.content)
        tokens_out = estimate_tokens(score.reasoning)
        return score, tokens_in, tokens_out

    return recorder.call_model("judge", "fake-judge", score_the_answer)


def share_found(words: set[str], in_words: set[str]) -> float:
    """The share of `words` that also appear in `in_words`. 0.0 when there are no words."""
    if not words:
        return 0.0
    return len(words & in_words) / len(words)
