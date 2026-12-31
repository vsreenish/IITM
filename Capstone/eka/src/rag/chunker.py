"""chunker.py — Step 2 of the pipeline: cut each document into chunks.

A chunk is a piece of a document, small enough to embed and to hand to the
answering model. This file holds two ways of cutting:

    fixed      cut every N characters, wherever that falls
    sentence   pack whole sentences together, up to N characters

Every chunk is an exact slice of its document:

    chunk.text == document.text[chunk.start:chunk.end]

Because a chunk remembers where it sits, we can later ask "does this chunk
cover the section that holds the answer?" for any way of cutting.

See the chunks of one document (run from the eka folder):

    python -m src.rag.chunker data/corpus/hr-leave-policy.md
    python -m src.rag.chunker data/corpus/hr-leave-policy.md fixed
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from pydantic import Field, model_validator

from src.ingest.loaders import parse_document
from src.rag.types import Chunk, Document, Settings

# A span is a (start, end) pair of positions in the document's text.
Span = tuple[int, int]


# ─── Settings ───────────────────────────────────────────────────────────────
# Each way of cutting has its own settings. Pydantic checks the ranges, so a
# chunk size of 5 or an overlap larger than the chunk is refused with a message.

class FixedSettings(Settings):
    size: int = Field(500, ge=50, le=5000)        # characters per chunk
    overlap: int = Field(50, ge=0, le=2000)       # characters shared with the previous chunk

    @model_validator(mode="after")
    def overlap_must_be_smaller_than_size(self):
        if self.overlap >= self.size:
            raise ValueError("overlap must be smaller than size")
        return self


class SentenceSettings(Settings):
    size: int = Field(500, ge=50, le=5000)         # the most characters a chunk may hold
    overlap_sentences: int = Field(0, ge=0, le=5)  # sentences repeated from the previous chunk
    respect_sections: bool = True                  # never let a chunk cross a "## " heading


# ─── Way 1: fixed-size chunks ───────────────────────────────────────────────

def chunk_fixed(document: Document, settings: FixedSettings) -> list[Chunk]:
    """Cut the text every `size` characters.

    Each chunk starts `size - overlap` characters after the one before, so
    neighbours share `overlap` characters. A sentence that one cut splits in
    two then has a chance of appearing whole in the next chunk.
    """
    text_length = len(document.text)
    step = settings.size - settings.overlap

    spans: list[Span] = []
    start = 0

    while start < text_length:
        end = min(start + settings.size, text_length)
        spans.append((start, end))

        reached_the_end = end == text_length
        if reached_the_end:
            break
        start = start + step

    return make_chunks(document, spans)


# ─── Way 2: sentence-aware chunks ───────────────────────────────────────────

def chunk_sentence(document: Document, settings: SentenceSettings) -> list[Chunk]:
    """Pack whole sentences together, up to `size` characters. Never cut inside a sentence.

    Step A: decide the regions to work in (each section, or the whole document).
    Step B: find the sentences in a region.
    Step C: pack neighbouring sentences into chunks.
    """
    if settings.respect_sections:
        regions = [(section.start, section.end) for section in document.sections]
    else:
        regions = [(0, len(document.text))]

    spans: list[Span] = []
    for region_start, region_end in regions:
        sentences = find_sentences(document.text, region_start, region_end,
                                   longest_allowed=settings.size)
        spans += pack_sentences(sentences, settings.size, settings.overlap_sentences)

    return make_chunks(document, spans)


# Where one sentence ends and the next begins.
SENTENCE_BOUNDARY = re.compile(r"""
      (?<=[.!?])\s+                # the space after a full stop, ! or ?
    | \n\s*\n                      # a blank line
    | \n(?=[ \t]*                  # a line break, when the next line starts with:
          (?: \|                   #     a table row
            | [-*+][ ]             #     a list item
            | \d+\.[ ]             #     a numbered item
            | \#                   #     a heading
          ))
""", re.VERBOSE)


def find_sentences(text: str, region_start: int, region_end: int,
                   longest_allowed: int) -> list[Span]:
    """Return the span of every sentence between region_start and region_end.

    Text with no punctuation at all (a long run of words) would be one enormous
    "sentence", so anything longer than `longest_allowed` is cut into pieces of
    that length.
    """
    boundaries = [(match.start(), match.end())
                  for match in SENTENCE_BOUNDARY.finditer(text, region_start, region_end)]
    # The end of the region closes the last sentence.
    boundaries.append((region_end, region_end))

    sentences: list[Span] = []
    sentence_start = region_start

    for boundary_start, boundary_end in boundaries:
        start, end = trim_whitespace(text, sentence_start, boundary_start)

        while end - start > longest_allowed:
            sentences.append((start, start + longest_allowed))
            start, end = trim_whitespace(text, start + longest_allowed, end)

        if start < end:
            sentences.append((start, end))

        sentence_start = boundary_end    # the next sentence begins after this boundary

    return sentences


def pack_sentences(sentences: list[Span], size: int, overlap_sentences: int) -> list[Span]:
    """Group neighbouring sentences into chunks of at most `size` characters."""
    chunk_spans: list[Span] = []
    current: list[Span] = []    # the sentences of the chunk being built

    for sentence in sentences:
        sentence_end = sentence[1]

        if current and too_long(current, sentence_end, size):
            chunk_spans.append(span_of(current))

            # Start the next chunk with the last few sentences of this one (the overlap) ...
            current = current[-overlap_sentences:] if overlap_sentences else []

            # ... but drop any of them that would not fit beside the new sentence.
            while current and too_long(current, sentence_end, size):
                current.pop(0)

        current.append(sentence)

    if current:
        chunk_spans.append(span_of(current))

    return chunk_spans


def too_long(current: list[Span], sentence_end: int, size: int) -> bool:
    """Would the chunk being built exceed `size` if it ran up to sentence_end?"""
    chunk_start = current[0][0]
    return sentence_end - chunk_start > size


def span_of(sentences: list[Span]) -> Span:
    """One span from the start of the first sentence to the end of the last."""
    first_sentence = sentences[0]
    last_sentence = sentences[-1]
    return first_sentence[0], last_sentence[1]


# ─── Shared by both ways ────────────────────────────────────────────────────

def trim_whitespace(text: str, start: int, end: int) -> Span:
    """Shrink a span so it neither starts nor ends on a space or line break."""
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return start, end


def make_chunks(document: Document, spans: list[Span]) -> list[Chunk]:
    """Turn spans into Chunk records, numbered in reading order."""
    chunks: list[Chunk] = []

    for start, end in spans:
        start, end = trim_whitespace(document.text, start, end)

        nothing_left = start == end
        if nothing_left:
            continue

        chunk_number = len(chunks)
        chunks.append(Chunk(
            chunk_id=f"{document.doc_id}:c{chunk_number}",
            doc_id=document.doc_id,
            text=document.text[start:end],
            start=start,
            end=end,
            section_ids=document.sections_in(start, end),
            metadata=dict(document.metadata),
        ))

    return chunks


# ─── Try it from the command line ───────────────────────────────────────────

def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m src.rag.chunker <document.md> [fixed|sentence]")
        return

    path = Path(sys.argv[1])
    way = sys.argv[2] if len(sys.argv) > 2 else "sentence"

    document = parse_document(path.stem, path.read_text(encoding="utf-8"))
    if way == "fixed":
        chunks = chunk_fixed(document, FixedSettings())
    else:
        chunks = chunk_sentence(document, SentenceSettings())

    print(f"{document.doc_id}: {len(chunks)} chunks with the '{way}' chunker\n")
    for chunk in chunks:
        first_line = chunk.text.splitlines()[0][:60]
        sections = ", ".join(chunk.section_ids)
        size = len(chunk.text)
        print(f"  {chunk.chunk_id:<24} {size:>4} chars   section {sections:<6} {first_line}")


if __name__ == "__main__":
    main()
