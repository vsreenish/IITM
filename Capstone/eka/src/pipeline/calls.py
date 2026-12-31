"""calls.py — the one doorway every model call goes through.

Nothing in this project calls a model directly. It hands the call to a
CallRecorder, which does four things:

    1. times the call
    2. tries again when the failure is a passing one (rate limit, timeout)
    3. works out what the call cost
    4. writes it down as a ModelCall

Because every call goes this way, the cost and latency figures of a run cannot
drift apart from what actually happened.

    recorder = CallRecorder()
    answer = recorder.call_model("generate", "gpt-4o-mini", ask_the_model)
    recorder.calls        # → [ModelCall(stage="generate", cost_usd=..., ...)]
"""
from __future__ import annotations

import time
from typing import Callable

from pydantic import BaseModel

from src.pipeline.cost import cost_usd


class TransientError(Exception):
    """A failure worth trying again: a rate limit, a timeout, a network blip."""


# ─── Clocks ─────────────────────────────────────────────────────────────────
# A live run uses the real clock. An offline run uses the fake one, where
# "sleeping" moves the time forward instantly: the run is fast, and its
# latency figures are the same every time.

class RealClock:
    def now(self) -> float:
        return time.perf_counter()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)


class FakeClock:
    def __init__(self) -> None:
        self.time_now = 0.0

    def now(self) -> float:
        return self.time_now

    def sleep(self, seconds: float) -> None:
        self.time_now += seconds


# ─── One recorded call ──────────────────────────────────────────────────────

class ModelCall(BaseModel):
    stage: str                        # "embed", "generate", "judge" or "suggest"
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    latency_ms: float                 # includes the waiting between tries
    retries: int
    question_id: str | None = None    # None = made while building the index


# ─── The recorder ───────────────────────────────────────────────────────────

class CallRecorder:
    def __init__(self, clock: RealClock | FakeClock | None = None) -> None:
        self.clock = clock or RealClock()
        self.calls: list[ModelCall] = []
        self.question_id: str | None = None    # the runner sets this before each question

    def call_model(self, stage: str, model: str, function: Callable,
                   tries: int = 3, wait_seconds: float = 0.2):
        """Run `function` and record the call. Returns what the function produced.

        `function` takes nothing and returns (result, tokens_in, tokens_out).
        After a TransientError the wait doubles each time: 0.2 s, then 0.4 s.
        After the last try the error is passed on and nothing is recorded.
        """
        started = self.clock.now()
        retries = 0

        while True:
            try:
                result, tokens_in, tokens_out = function()
                break
            except TransientError:
                that_was_the_last_try = retries >= tries - 1
                if that_was_the_last_try:
                    raise
                self.clock.sleep(wait_seconds * 2 ** retries)
                retries += 1

        seconds_taken = self.clock.now() - started
        self.calls.append(ModelCall(
            stage=stage,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=cost_usd(model, tokens_in, tokens_out),
            latency_ms=seconds_taken * 1000,
            retries=retries,
            question_id=self.question_id,
        ))
        return result
