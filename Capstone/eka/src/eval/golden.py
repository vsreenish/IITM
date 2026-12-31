"""golden.py — the golden set: the questions whose correct answers are already known.

One question is one line of data/golden_set_full.jsonl:

    {"id": "q01",
     "question": "How many days of annual leave do I get?",
     "ideal_answer": "25 days a year for full-time employees.",
     "tags": ["leave", "easy"],
     "difficulty": "easy",
     "expected_sources": ["hr-leave-policy#1"],
     "expected_behaviour": "answer"}

`expected_sources` says where the answer lives: "document#section". It names a
place in the documents, not a chunk, so the same golden set can mark every way
of chunking.

This file, top to bottom:

    1. The shape of one question
    2. Reading and saving the set
    3. Looking up the sources a question points at
    4. The checks that guard the set
    5. Describing the set (kind of question, coverage per document)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from src.rag.types import Document
from src.workbench.text import content_words

DIFFICULTIES = ("easy", "medium", "hard")

# Milestone 1 asks for 20 questions in this mix, at least 16 of them answerable.
MIX = {"easy": 8, "medium": 8, "hard": 4}
MIN_ANSWERABLE = 16


# ─── 1. The shape of one question ───────────────────────────────────────────

class GoldenQuestion(BaseModel):
    id: str
    question: str
    ideal_answer: str
    tags: list[str] = Field(default_factory=list)
    difficulty: Literal["easy", "medium", "hard"] | None = None
    expected_sources: list[str] = Field(default_factory=list)
    expected_behaviour: Literal["answer", "refuse", "escalate"] = "answer"
    evidence: list[str] = Field(default_factory=list)      # optional: exact supporting sentences
    # Who wrote the ideal answer:
    #     "human"              a person wrote it
    #     "llm_draft"          a model drafted it and it was saved unchanged
    #     "llm_draft_edited"   a model drafted it and a person changed it before saving
    answer_origin: Literal["human", "llm_draft", "llm_draft_edited"] = "human"

    @model_validator(mode="after")
    def answerable_questions_need_sources(self):
        if self.expected_behaviour == "answer" and not self.expected_sources:
            raise ValueError(f"{self.id}: an answerable question needs expected_sources")
        return self


# ─── 2. Reading and saving the set ──────────────────────────────────────────

def load_golden(path: str | Path) -> list[GoldenQuestion]:
    """Read the file, one question per line. A bad line is reported with its line number."""
    questions = []
    lines = Path(path).read_text(encoding="utf-8").splitlines()

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            questions.append(GoldenQuestion(**json.loads(line)))
        except Exception as error:
            raise ValueError(f"{path}, line {line_number}: {error}") from error

    ids = [question.id for question in questions]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path}: duplicate question ids")

    return questions


def save_golden(path: str | Path, questions: list[GoldenQuestion]) -> None:
    """Write the set, one question per line, in id order.

    The new file is written beside the old one first and swapped in only when
    it is complete, so a crash half-way cannot leave a broken golden set.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    lines = []
    for question in sorted(questions, key=lambda question: question.id):
        as_data = tidy(question).model_dump(mode="json")
        lines.append(json.dumps(as_data, ensure_ascii=False))

    file_text = "\n".join(lines)
    if lines:
        file_text += "\n"

    temporary_path = path.with_suffix(path.suffix + ".tmp")
    temporary_path.write_text(file_text, encoding="utf-8")
    os.replace(temporary_path, path)


def tidy(question: GoldenQuestion) -> GoldenQuestion:
    """Trim stray spaces, and keep the difficulty as the last tag.

    The milestone's example file writes the difficulty as a tag, so we do too.
    """
    tags = []
    for tag in question.tags:
        tag = tag.strip()
        if tag and tag.lower() not in DIFFICULTIES:
            tags.append(tag)
    if question.difficulty:
        tags.append(question.difficulty)

    evidence = [sentence.strip() for sentence in question.evidence if sentence.strip()]

    return question.model_copy(update={
        "question": question.question.strip(),
        "ideal_answer": question.ideal_answer.strip(),
        "tags": tags,
        "evidence": evidence,
    })


def next_id(questions: list[GoldenQuestion]) -> str:
    """The lowest id that is not in use: q01, q02, ..."""
    ids_in_use = {question.id for question in questions}

    number = 1
    while f"q{number:02d}" in ids_in_use:
        number += 1
    return f"q{number:02d}"


def golden_hash(questions: list[GoldenQuestion]) -> str:
    """A short fingerprint that changes whenever any question or answer changes.

    Every run records it. Two runs with different fingerprints were marked
    against different golden sets, so their scores cannot be compared.
    """
    as_data = [question.model_dump(mode="json") for question in questions]
    as_text = json.dumps(as_data, sort_keys=True)
    return hashlib.sha256(as_text.encode()).hexdigest()[:16]


# ─── 3. Looking up the sources a question points at ─────────────────────────

def split_source(ref: str) -> tuple[str, str | None]:
    """Split a reference into (document, section).

        "hr-leave-policy#3"  →  ("hr-leave-policy", "3")
        "hr-leave-policy"    →  ("hr-leave-policy", None)
    """
    doc_id, _, section_id = ref.partition("#")
    return doc_id, (section_id or None)


def document_ids(refs: list[str]) -> set[str]:
    """The documents a list of references points into."""
    return {split_source(ref)[0] for ref in refs}


def source_text(documents: list[Document], ref: str) -> str | None:
    """The text a reference points at. None if it points at nothing.

    A reference without a section ("hr-leave-policy") means the whole document.
    """
    doc_id, section_id = split_source(ref)

    document = find_document(documents, doc_id)
    if document is None:
        return None
    if section_id is None:
        return document.text.strip()
    return document.section_text(section_id)


def find_document(documents: list[Document], doc_id: str) -> Document | None:
    for document in documents:
        if document.doc_id == doc_id:
            return document
    return None


def all_sources(documents: list[Document]) -> dict[str, str]:
    """Every section that can be cited, with a readable label.

        {"hr-leave-policy#3": "hr-leave-policy#3 · Notice periods", ...}
    """
    labels = {}
    for document in documents:
        for section in document.sections:
            ref = f"{document.doc_id}#{section.id}"
            labels[ref] = f"{ref} · {section.title}"
    return labels


def appears_in(sentence: str, passage: str) -> bool:
    """Is the sentence in the passage, word for word?

    Line breaks, capitals, Markdown bold marks and the punctuation that ends the
    quote are ignored, so a clause quoted from the middle of a sentence counts.
    A changed number or a stitched-together quote does not.
    """
    wanted = plain(sentence).rstrip(" .;:,!?")
    if not wanted:
        return False
    return wanted in plain(passage)


def plain(text: str) -> str:
    """Lower case, single spaces, and no Markdown emphasis marks."""
    without_marks = re.sub(r"[*`]", "", text)
    single_spaced = re.sub(r"\s+", " ", without_marks)
    return single_spaced.strip().lower()


# ─── 4. The checks that guard the set ───────────────────────────────────────
# "fix" stands between this set and one that can be submitted.
# "note" is worth a look, and may be fine.

class Issue(BaseModel):
    question_id: str | None     # None = a problem with the set as a whole
    level: Literal["fix", "note"]
    message: str


def check_golden(questions: list[GoldenQuestion], documents: list[Document]) -> list[Issue]:
    """Every problem with the set: first question by question, then the set as a whole."""
    issues: list[Issue] = []
    questions_so_far: dict[str, str] = {}    # question text → the id that asked it first

    for question in sorted(questions, key=lambda question: question.id):
        found = (
            check_the_text(question, questions_so_far)
            + check_the_sources(question, documents)
            + check_the_difficulty_fits(question)
        )
        for level, message in found:
            issues.append(Issue(question_id=question.id, level=level, message=message))

    for message in check_the_whole_set(questions):
        issues.append(Issue(question_id=None, level="fix", message=message))

    return issues


def check_the_text(question: GoldenQuestion, questions_so_far: dict[str, str]) -> list[tuple]:
    """The question, its ideal answer and its difficulty are all there, and it is not a repeat."""
    found = []
    question_text = plain(question.question)

    if not question.question.strip():
        found.append(("fix", "The question is empty."))
    elif question_text in questions_so_far:
        found.append(("fix", f"Same question as {questions_so_far[question_text]}."))
    else:
        questions_so_far[question_text] = question.id

    if not question.ideal_answer.strip():
        found.append(("fix", "No ideal answer yet."))

    if question.answer_origin == "llm_draft":
        found.append(("fix", "The ideal answer is exactly as a model drafted it. "
                             "Check it against the source and put it in your own words."))

    if question.answer_origin == "llm_draft_edited":
        found.append(("note", "The ideal answer began as a model's draft. The capstone asks for "
                              "answers written by you: look at it again before you submit."))

    if question.difficulty is None:
        found.append(("fix", "No difficulty chosen."))

    return found


def check_the_sources(question: GoldenQuestion, documents: list[Document]) -> list[tuple]:
    """Every source exists, and every supporting sentence really is in one of them."""
    found = []
    passages = []

    for ref in question.expected_sources:
        passage = source_text(documents, ref)
        if passage is None:
            found.append(("fix", f"Source {ref} does not exist in the documents."))
            continue
        passages.append(passage)

        doc_id, _ = split_source(ref)
        document = find_document(documents, doc_id)
        if document.metadata.get("status") == "superseded":
            found.append(("note", f"Source {ref} is a superseded document."))

    for sentence in question.evidence:
        in_a_source = any(appears_in(sentence, passage) for passage in passages)
        if passages and not in_a_source:
            found.append(("fix", "Supporting sentence not found word for word in its sources: "
                                 f"\"{sentence[:60]}\""))

    return found


def check_the_difficulty_fits(question: GoldenQuestion) -> list[tuple]:
    """Easy = one document. Medium = combining documents. Hard = cannot be fully answered."""
    found = []
    number_of_documents = len(document_ids(question.expected_sources))
    should_be_answered = question.expected_behaviour == "answer"

    if question.difficulty == "easy" and number_of_documents > 1:
        found.append(("note", f"Marked easy but needs {number_of_documents} documents; "
                              "easy means one document."))

    if question.difficulty == "medium" and number_of_documents == 1 and should_be_answered:
        found.append(("note", "Marked medium but needs one document; "
                              "medium means combining documents."))

    if question.difficulty == "hard" and should_be_answered:
        found.append(("note", "Marked hard but expected to be answered; hard questions are "
                              "ones the documents cannot fully answer."))

    if question.difficulty in ("easy", "medium") and not should_be_answered:
        found.append(("note", "Expected to be declined or escalated but marked "
                              f"{question.difficulty}."))

    return found


def check_the_whole_set(questions: list[GoldenQuestion]) -> list[str]:
    """20 questions, 8 easy / 8 medium / 4 hard, at least 16 answerable."""
    messages = []
    total_wanted = sum(MIX.values())

    if len(questions) != total_wanted:
        messages.append(f"{len(questions)} of {total_wanted} questions written.")

    for difficulty, wanted in MIX.items():
        have = sum(question.difficulty == difficulty for question in questions)
        if have != wanted:
            messages.append(f"{difficulty.capitalize()}: {have} of {wanted}.")

    answerable = sum(question.expected_behaviour == "answer" for question in questions)
    if len(questions) >= total_wanted and answerable < MIN_ANSWERABLE:
        messages.append(f"Only {answerable} questions are answerable; "
                        f"at least {MIN_ANSWERABLE} are required.")

    return messages


# ─── 5. Describing the set ──────────────────────────────────────────────────

def describe(question: GoldenQuestion, documents: list[Document]) -> dict:
    """Facts about a question that predict how hard it is to retrieve for.

    They are worked out from the question and its sources, never typed in.
    """
    passages = []
    for ref in question.expected_sources:
        passage = source_text(documents, ref)
        if passage:
            passages.append(passage)

    number_of_documents = len(document_ids(question.expected_sources))

    # The kind of question.
    if question.expected_behaviour == "refuse":
        kind = "refusal"
    elif question.expected_behaviour == "escalate":
        kind = "escalation"
    elif number_of_documents > 1:
        kind = "cross-document"
    else:
        kind = "lookup"

    # Word overlap: the share of the question's words that also appear in its sources.
    # High overlap suits keyword search; low overlap needs search by meaning.
    question_words = set(content_words(question.question))
    source_words = set()
    for passage in passages:
        source_words.update(content_words(passage))

    if question_words and passages:
        shared_words = question_words & source_words
        word_overlap = round(len(shared_words) / len(question_words), 2)
    else:
        word_overlap = None

    # A line that starts with "|" is a table row.
    source_has_table = any(re.search(r"^\s*\|", passage, re.MULTILINE) for passage in passages)

    return {
        "kind": kind,
        "documents": number_of_documents,
        "word_overlap": word_overlap,
        "source_has_table": source_has_table,
    }


def coverage(questions: list[GoldenQuestion], documents: list[Document]) -> list[dict]:
    """For each document: how many questions point at it, and how many of its sections they use."""
    rows = []

    for document in documents:
        questions_asking = 0
        sections_used = set()

        for question in questions:
            points_here = False
            for ref in question.expected_sources:
                doc_id, section_id = split_source(ref)
                if doc_id != document.doc_id:
                    continue
                points_here = True
                if section_id is not None:
                    sections_used.add(section_id)
            if points_here:
                questions_asking += 1

        rows.append({
            "document": document.doc_id,
            "category": str(document.metadata.get("category", "")),
            "questions": questions_asking,
            "sections_used": len(sections_used),
            "sections": len(document.sections),
        })

    return rows
