"""naive_rag.py — the question-answering pipeline: retrieve, then generate.

    pipeline = RagPipeline.from_folder("data/corpus", offline_config())
    answer = pipeline.ask("How many days of annual leave do I get?")

Making the pipeline builds the index (chunk, embed, store). After that each
question takes two steps:

    Step 1  retrieve   find the chunks most likely to hold the answer
    Step 2  generate   write the answer from those chunks

One class is used everywhere a question is answered: by the evaluation runner
and by the /ask endpoint. So what is measured is what is served.
"""
from __future__ import annotations

from pathlib import Path

from src.ingest.loaders import load_corpus
from src.pipeline.calls import CallRecorder
from src.pipeline.models import Answer
from src.rag.generate import to_answer
from src.rag.index import build_index
from src.rag.types import Document, Generation, Hit
from src.workbench.config import PipelineConfig


class RagPipeline:
    def __init__(self, documents: list[Document], config: PipelineConfig,
                 recorder: CallRecorder | None = None) -> None:
        """Build the index. The model calls this takes are recorded on `recorder`."""
        self.config = config
        self.documents = documents
        self.index = build_index(documents, config, recorder or CallRecorder())

        self.retriever, self.retrieve_settings = config.method_and_settings("retrieve")
        self.generator, self.generate_settings = config.method_and_settings("generate")

    @classmethod
    def from_folder(cls, corpus_folder: str | Path, config: PipelineConfig,
                    recorder: CallRecorder | None = None) -> "RagPipeline":
        """Read the documents in a folder, then build the pipeline over them."""
        documents = load_corpus(corpus_folder)
        return cls(documents, config, recorder)

    # ─── Step 1: retrieve ───────────────────────────────────────────────────

    def retrieve(self, question: str, recorder: CallRecorder) -> list[Hit]:
        return self.retriever.function(question, self.index, self.retrieve_settings, recorder)

    # ─── Step 2: generate ───────────────────────────────────────────────────

    def generate(self, question: str, hits: list[Hit], recorder: CallRecorder) -> Generation:
        return self.generator.function(question, hits, self.generate_settings, recorder)

    # ─── Both steps: what the /ask endpoint calls ───────────────────────────

    def ask(self, question: str, recorder: CallRecorder | None = None) -> Answer:
        """Answer one question in the six-field API shape, with what its model calls cost."""
        recorder = recorder or CallRecorder()
        calls_before = len(recorder.calls)

        hits = self.retrieve(question, recorder)
        generation = self.generate(question, hits, recorder)

        calls_for_this_question = recorder.calls[calls_before:]
        return to_answer(generation, calls_for_this_question)
