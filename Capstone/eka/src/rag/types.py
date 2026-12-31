"""types.py — the data shapes every pipeline stage passes to the next.

Read top to bottom, they follow one question through the pipeline:

    Document    a file from the corpus, with its sections
    Chunk       a piece of a document, small enough to embed
    Index       all the chunks, stored so they can be searched
    Hit         one chunk that a search returned, with its score
    Generation  the answer written from the hits
    JudgeScore  how good that answer was

Positions are character offsets into `Document.text`. Because a chunk records
where it sits in its document, "did the search find the evidence?" can be
answered for any way of chunking: the evidence is a (document, section) pair,
and a chunk counts if it overlaps that section.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field


# ─── Settings ───────────────────────────────────────────────────────────────
# Every method (a chunker, a retriever, ...) has a settings class built on this.

class Settings(BaseModel):
    """A method's settings. A misspelt setting is an error; it is never ignored."""
    model_config = ConfigDict(extra="forbid")


class NoSettings(Settings):
    """For a method that has nothing to set."""


# ─── Documents ──────────────────────────────────────────────────────────────

class Section(BaseModel):
    id: str            # "3" for "## 3. Notice periods"; "0" for text before the first heading
    title: str
    start: int         # where the section starts in Document.text
    end: int           # where it ends (the start of the next section)


class Document(BaseModel):
    doc_id: str        # the file name without its ending, e.g. "hr-leave-policy"
    title: str
    metadata: dict = Field(default_factory=dict)    # the front matter: category, version, ...
    text: str
    sections: list[Section]
    words: int = 0     # the whole file, front matter included, as a word counter reports it

    def sections_in(self, start: int, end: int) -> list[str]:
        """The ids of the sections that the span from start to end overlaps."""
        overlapping = []
        for section in self.sections:
            if section.start < end and start < section.end:
                overlapping.append(section.id)
        return overlapping

    def section_text(self, section_id: str) -> str | None:
        """The text of one section, heading included. None if there is no such section."""
        for section in self.sections:
            if section.id == section_id:
                return self.text[section.start:section.end].strip()
        return None


# ─── Chunks ─────────────────────────────────────────────────────────────────

class Chunk(BaseModel):
    chunk_id: str      # "<doc_id>:c<running number>", e.g. "hr-leave-policy:c4"
    doc_id: str
    text: str          # always exactly Document.text[start:end]
    start: int
    end: int
    section_ids: list[str]
    metadata: dict = Field(default_factory=dict)

    @property
    def source_refs(self) -> list[str]:
        """What an answer cites for this chunk, e.g. ["hr-leave-policy#3"]."""
        return [f"{self.doc_id}#{section_id}" for section_id in self.section_ids]


@dataclass
class Index:
    """Everything a retriever searches. Built by build_index() in src/rag/index.py."""
    chunks: list[Chunk]
    store: object      # a vector store from src/rag/store.py, holding one vector per chunk
    embed: Callable    # embed(texts, recorder) -> vectors; questions use the same embedder
    stats: dict        # how many chunks, how long they are, how many embeddings were reused


# ─── Search results and answers ─────────────────────────────────────────────

class Hit(BaseModel):
    chunk: Chunk
    score: float       # how close the chunk is to the question; higher is closer
    rank: int          # 1 = best


class Generation(BaseModel):
    content: str
    sources: list[str]     # the "doc_id#section" references the answer relies on
    confidence: float
    abstained: bool        # True when the answer is "I don't know"


class JudgeScore(BaseModel):
    faithfulness: float    # is the answer supported by the retrieved text?
    relevance: float       # does it address the question?
    completeness: float    # does it cover the ideal answer?
    grounded: bool
    correct: bool
    reasoning: str
    proxy: bool = False    # True when scored by a rule-based stand-in, not a model
