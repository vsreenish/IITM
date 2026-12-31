"""corpus_checks.py — check a corpus against the Milestone 1 corpus requirements.

The three rules and their limits come from the Milestone 1 brief ("Corpus
Requirements") and the learner guide's Filter 2:

    1. 10 to 30 documents (8 or 9 needs the instructor's sign-off)
    2. 500 to 3,000 words in each document
    3. at least 5 documents in each major topic

"Rights status" is also required there, but a program cannot check it.
"""
from __future__ import annotations

from collections import Counter
from typing import Literal

from pydantic import BaseModel

from src.rag.types import Document

DOCS_MIN, DOCS_MAX = 10, 30
DOCS_BORDERLINE = 8                # 8 or 9 documents: allowed only with sign-off
WORDS_MIN, WORDS_MAX = 500, 3000
PER_TOPIC_MIN = 5


class CorpusCheck(BaseModel):
    key: str                # matches the help entry corpus.<key>
    requirement: str
    target: str
    found: str
    status: Literal["met", "borderline", "not met"]


def check_corpus(documents: list[Document]) -> list[CorpusCheck]:
    """The three checks, in the order the brief lists them."""
    return [
        check_document_count(documents),
        check_words_per_document(documents),
        check_documents_per_topic(documents),
    ]


# ─── Rule 1: how many documents ─────────────────────────────────────────────

def check_document_count(documents: list[Document]) -> CorpusCheck:
    count = len(documents)

    if DOCS_MIN <= count <= DOCS_MAX:
        status = "met"
        found = str(count)
    elif DOCS_BORDERLINE <= count < DOCS_MIN:
        status = "borderline"
        found = f"{count} (needs instructor sign-off)"
    elif count < DOCS_BORDERLINE:
        status = "not met"
        found = f"{count} (too few)"
    else:
        status = "not met"
        found = f"{count} (trim before locking)"

    return CorpusCheck(
        key="documents",
        requirement="Documents",
        target=f"{DOCS_MIN}–{DOCS_MAX}",
        found=found,
        status=status,
    )


# ─── Rule 2: how long each document is ──────────────────────────────────────

def check_words_per_document(documents: list[Document]) -> CorpusCheck:
    shortest = min(document.words for document in documents)
    longest = max(document.words for document in documents)
    found = f"{shortest:,}–{longest:,}"

    outside_the_range = [document for document in documents
                         if not WORDS_MIN <= document.words <= WORDS_MAX]
    if outside_the_range:
        names = [f"{document.doc_id} {document.words:,}" for document in outside_the_range]
        found += " (outside: " + ", ".join(names) + ")"

    return CorpusCheck(
        key="words",
        requirement="Words per document",
        target=f"{WORDS_MIN}–{WORDS_MAX:,}",
        found=found,
        status="not met" if outside_the_range else "met",
    )


# ─── Rule 3: how many documents per topic ───────────────────────────────────
# A document's topic is the "category" in its front matter.

def check_documents_per_topic(documents: list[Document]) -> CorpusCheck:
    per_topic = Counter()
    for document in documents:
        topic = document.metadata.get("category")
        if topic:
            per_topic[str(topic)] += 1

    without_a_topic = len(documents) - sum(per_topic.values())

    if not per_topic:
        found = "no category in the documents' front matter"
        status = "not met"
    else:
        found = " · ".join(f"{topic} {count}" for topic, count in sorted(per_topic.items()))
        if without_a_topic:
            found += f" · no category {without_a_topic}"

        smallest_topic = min(per_topic.values())
        every_topic_is_big_enough = smallest_topic >= PER_TOPIC_MIN
        status = "met" if every_topic_is_big_enough and not without_a_topic else "not met"

    return CorpusCheck(
        key="topics",
        requirement="Documents per major topic",
        target=f"≥{PER_TOPIC_MIN}",
        found=found,
        status=status,
    )
