"""config.py — a configuration: which method each stage uses, and with what settings.

A configuration is the recipe for one run. Written out, it looks like this:

    chunk     sentence       size 500, overlap_sentences 0, respect_sections True
    embed     fake-hash      dim 512, delay_ms 5
    store     memory
    retrieve  dense          k 3
    generate  fake-extract   abstain_below 0.15, ...
    judge     fake-overlap   correct_at 0.5, grounded_at 0.8

Only the settings you want to change need to be given; the rest take the
method's defaults.

    config = offline_config(chunk=StageChoice(method="fixed", settings={"size": 200}))
"""
from __future__ import annotations

import hashlib
import json

from pydantic import BaseModel, Field

from src.rag.types import Settings
from src.workbench.menu import MODEL_STAGES, STAGES, Method, find_method


class StageChoice(BaseModel):
    """The choice for one stage: a method by name, and any settings changed from its defaults."""
    method: str
    settings: dict = Field(default_factory=dict)


class PipelineConfig(BaseModel):
    stages: dict[str, StageChoice]        # one choice for each of the six stages

    def method_and_settings(self, stage: str) -> tuple[Method, Settings]:
        """The method chosen for a stage, and its settings with the defaults filled in.

        A setting that is out of range or misspelt is refused here, with a message.
        """
        choice = self.stages[stage]
        method = find_method(stage, choice.method)
        settings = method.settings_class(**choice.settings)
        return method, settings

    def written_out(self) -> dict:
        """The whole configuration with every default written out.

            {"chunk": {"method": "sentence", "settings": {"size": 500, ...}}, ...}

        Two configurations that mean the same thing are then equal, whether a
        default was typed in or left out. This is what a run records.
        """
        written = {}
        for stage in STAGES:
            method, settings = self.method_and_settings(stage)
            written[stage] = {
                "method": method.name,
                "settings": settings.model_dump(mode="json"),
            }
        return written

    def hash(self) -> str:
        """A short fingerprint of the configuration. Same recipe, same fingerprint."""
        as_text = json.dumps(self.written_out(), sort_keys=True)
        return hashlib.sha256(as_text.encode()).hexdigest()[:12]

    def is_fake(self) -> bool:
        """Does any stage use an offline stand-in?"""
        for stage in STAGES:
            method, _ = self.method_and_settings(stage)
            if method.fake:
                return True
        return False

    def uses_a_real_model(self) -> bool:
        """Does any of the three model stages use a real model, not a stand-in?"""
        for stage in MODEL_STAGES:
            method, _ = self.method_and_settings(stage)
            if not method.fake:
                return True
        return False

    def differing_stages(self, other: "PipelineConfig") -> list[str]:
        """The stages where this configuration and another one differ."""
        mine = self.written_out()
        theirs = other.written_out()
        return [stage for stage in STAGES if mine[stage] != theirs[stage]]


def offline_config(**changes: StageChoice) -> PipelineConfig:
    """The all-offline configuration: the starting point for wiring tests and the --fake baseline.

    Pass a stage name to change that stage:

        offline_config(retrieve=StageChoice(method="dense", settings={"k": 5}))
    """
    stages = {
        "chunk":    StageChoice(method="sentence"),
        "embed":    StageChoice(method="fake-hash"),
        "store":    StageChoice(method="memory"),
        "retrieve": StageChoice(method="dense"),
        "generate": StageChoice(method="fake-extract"),
        "judge":    StageChoice(method="fake-overlap"),
    }
    stages.update(changes)
    return PipelineConfig(stages=stages)


def live_config(**changes: StageChoice) -> PipelineConfig:
    """The configuration with a real model at every model stage. It needs an API key and costs money.

        embed      OpenAI text-embedding-3-small
        generate   gpt-4o-mini, answering from the chunks with citations
        judge      gpt-4o, marking faithfulness, relevance and completeness
    """
    stages = {
        "chunk":    StageChoice(method="sentence"),
        "embed":    StageChoice(method="openai-small"),
        "store":    StageChoice(method="memory"),
        "retrieve": StageChoice(method="dense"),
        "generate": StageChoice(method="grounded"),
        "judge":    StageChoice(method="rubric"),
    }
    stages.update(changes)
    return PipelineConfig(stages=stages)
