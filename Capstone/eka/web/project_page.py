"""project_page.py — the Project screen: what is in the corpus.

    GET /project?project=northwind

It shows, top to bottom:

    four headline numbers      documents, words, sections, golden questions
    the list of documents
    the Milestone 1 corpus requirements, and whether they are met (capstone corpus only)
    a reader for any one document

Filled-in template: templates/project.html
"""
from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from src.ingest.corpus_checks import check_corpus
from src.ingest.loaders import load_corpus
from src.rag.types import Document
from web.shared import HELP_CARDS, find_project, read_questions, render_markdown, show_page

router = APIRouter()


@router.get("/project", response_class=HTMLResponse)
def project_page(request: Request, project: str = "northwind"):
    chosen_project = find_project(project)
    documents = load_corpus(chosen_project.corpus_dir)
    questions = read_questions(chosen_project)

    # The Milestone 1 corpus requirements apply to the capstone corpus only.
    checks = check_corpus(documents) if chosen_project.capstone else []
    checks_met = sum(check.status == "met" for check in checks)

    page = {
        "tiles": headline_tiles(documents, len(questions), with_hints=chosen_project.capstone),
        "document_rows": document_rows(documents),
        "checks": checks,
        "checks_met": checks_met,
        "reader_documents": reader_documents(documents),
    }
    return show_page(request, "project.html", chosen_project, page)


def headline_tiles(documents: list[Document], number_of_questions: int,
                   with_hints: bool) -> list[dict]:
    """The four numbers at the top. `hover` is the line shown when the pointer rests on a tile."""
    total_words = sum(document.words for document in documents)
    total_sections = sum(len(document.sections) for document in documents)

    return [
        {
            "label": "Documents",
            "value": len(documents),
            "hover": HELP_CARDS["corpus.documents"]["short"] if with_hints else "",
        },
        {
            "label": "Words",
            "value": f"{total_words:,}",
            "hover": HELP_CARDS["corpus.words"]["short"] if with_hints else "",
        },
        {
            "label": "Sections",
            "value": total_sections,
            "hover": "",
        },
        {
            "label": "Golden questions",
            "value": number_of_questions or "None yet",
            "hover": HELP_CARDS["concept.golden-set"]["short"],
        },
    ]


def document_rows(documents: list[Document]) -> list[dict]:
    """One row per document for the table."""
    rows = []
    for document in documents:
        rows.append({
            "doc_id": document.doc_id,
            "title": document.title,
            "category": document.metadata.get("category", ""),
            "version": document.metadata.get("version", ""),
            "status": document.metadata.get("status", ""),
            "words": document.words,
            "sections": len(document.sections),
        })
    return rows


def reader_documents(documents: list[Document]) -> list[dict]:
    """Each document as the reader shows it: its facts on one line, then its text as HTML."""
    shown = []
    for document in documents:
        facts = [f"{name}: {value}" for name, value in document.metadata.items()]
        shown.append({
            "doc_id": document.doc_id,
            "title": document.title,
            "facts": " · ".join(facts),
            "html": render_markdown(document.text),
        })
    return shown
