"""loaders.py — Step 1 of the pipeline: read the corpus folder into Documents.

A corpus file is Markdown with an optional block of facts at the top (the
"front matter"), then the text, divided into sections by "## " headings:

    ---
    title: Leave Policy
    category: hr
    ---
    # Leave Policy

    ## 1. Annual leave
    Full-time employees receive 25 days ...

    ## 2. Carry over
    ...

Reading one file takes three steps:

    Step 1  split off the front matter       → Document.metadata
    Step 2  find where each section starts   → Document.sections
    Step 3  find the title                   → Document.title
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

import yaml

from src.rag.types import Document, Section

FILE_ENDINGS = {".md", ".txt"}

# The block between two "---" lines at the very top of a file.
FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)

# A line such as "## 3. Notice periods".
SECTION_HEADING = re.compile(r"^##[ \t]+(.+?)[ \t]*$", re.MULTILINE)

# "3. Notice periods"  →  "3" and "Notice periods".
NUMBERED_HEADING = re.compile(r"^(\d+[A-Za-z]?)\.\s+(.*)$")

# A line such as "# Leave Policy".
TITLE_HEADING = re.compile(r"^#[ \t]+(.+?)[ \t]*$", re.MULTILINE)


# ─── A whole folder ─────────────────────────────────────────────────────────

def load_corpus(corpus_folder: str | Path) -> list[Document]:
    """Read every .md and .txt file in the folder, in name order."""
    paths = []
    for path in Path(corpus_folder).iterdir():
        if path.suffix.lower() in FILE_ENDINGS:
            paths.append(path)
    paths.sort()

    if not paths:
        raise FileNotFoundError(f"No .md or .txt documents in {corpus_folder}")

    documents = []
    for path in paths:
        doc_id = path.stem                            # "hr-leave-policy.md" → "hr-leave-policy"
        file_text = path.read_text(encoding="utf-8")
        documents.append(parse_document(doc_id, file_text))
    return documents


# ─── One file ───────────────────────────────────────────────────────────────

def parse_document(doc_id: str, file_text: str) -> Document:
    """Turn the text of one file into a Document."""
    word_count = len(file_text.split())

    # Step 1: split off the front matter.
    metadata, text = split_front_matter(file_text)

    # Step 2: find where each section starts and ends.
    sections = find_sections(text)

    # Step 3: the title is in the front matter, or is the first "# " heading.
    title = find_title(doc_id, metadata, text)

    return Document(
        doc_id=doc_id,
        title=title,
        metadata=metadata,
        text=text,
        sections=sections,
        words=word_count,
    )


def split_front_matter(file_text: str) -> tuple[dict, str]:
    """Return (the facts in the front matter, the text after it)."""
    front_matter = FRONT_MATTER.match(file_text)
    if not front_matter:
        return {}, file_text

    facts = yaml.safe_load(front_matter.group(1)) or {}

    # Keep plain values as they are. Anything else (a date, a list) is kept as text.
    metadata = {}
    for name, value in facts.items():
        is_plain = isinstance(value, (str, int, float, bool))
        metadata[name] = value if is_plain else str(value)

    text_after = file_text[front_matter.end():]
    return metadata, text_after


def find_sections(text: str) -> list[Section]:
    """One Section per "## " heading, plus one for any text before the first heading."""
    headings = list(SECTION_HEADING.finditer(text))
    sections: list[Section] = []

    # Text before the first heading is section "0".
    first_heading_at = headings[0].start() if headings else len(text)
    text_before = text[:first_heading_at]
    if text_before.strip():
        sections.append(Section(id="0", title="(preamble)", start=0, end=first_heading_at))

    for number, heading in enumerate(headings):
        # A section runs until the next heading, or to the end of the text.
        is_last = number == len(headings) - 1
        section_end = len(text) if is_last else headings[number + 1].start()

        section_id, section_title = name_section(heading.group(1))
        sections.append(Section(
            id=section_id,
            title=section_title,
            start=heading.start(),
            end=section_end,
        ))

    return sections


def name_section(heading_text: str) -> tuple[str, str]:
    """Return (id, title) for a heading.

        "3. Notice periods"  →  ("3", "Notice periods")
        "Notes"              →  ("notes", "Notes")
    """
    numbered = NUMBERED_HEADING.match(heading_text)
    if numbered:
        return numbered.group(1), numbered.group(2)

    # No number: make an id from the words.
    words_only = re.sub(r"[^a-z0-9]+", "-", heading_text.lower()).strip("-")
    return words_only or "section", heading_text


def find_title(doc_id: str, metadata: dict, text: str) -> str:
    if metadata.get("title"):
        return str(metadata["title"])

    title_heading = TITLE_HEADING.search(text)
    if title_heading:
        return title_heading.group(1)

    return doc_id


# ─── Has the corpus changed? ────────────────────────────────────────────────

def corpus_hash(documents: list[Document]) -> str:
    """A short fingerprint that changes whenever any document's text or metadata changes.

    Every run records it, so two runs can be checked to have read the same documents.
    """
    fingerprint = hashlib.sha256()

    for document in sorted(documents, key=lambda document: document.doc_id):
        fingerprint.update(document.doc_id.encode())
        fingerprint.update(repr(sorted(document.metadata.items())).encode())
        fingerprint.update(document.text.encode())

    return fingerprint.hexdigest()[:16]
