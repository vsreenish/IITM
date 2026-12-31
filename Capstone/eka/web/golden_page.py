"""golden_page.py — the Golden set screen: write the questions and their correct answers.

    GET  /golden?project=northwind&question=q03     open the screen on one question
    GET  /golden?project=northwind&draft=2          open it on a draft from the Question helper
    POST /golden/save                               the Save button
    POST /golden/delete                             the Delete button

The left half of the screen is the editor for one question. The right half
shows the documents; ticking a section there says "the answer lives here".

A draft from the Question helper (helper_page.py) arrives here to be checked,
changed and saved. The editor remembers that a model drafted the answer, and
the saved question says so: see origin_of_answer() below.

Filled-in template: templates/golden.html
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.eval.golden import (
    DIFFICULTIES,
    MIX,
    GoldenQuestion,
    all_sources,
    check_golden,
    coverage,
    describe,
    next_id,
    save_golden,
)
from src.eval.question_helper import Draft, drafts_path, load_drafts, save_drafts
from src.ingest.loaders import load_corpus
from src.rag.types import Document
from src.workbench.projects import Project
from web.shared import (
    HELP_CARDS,
    find_project,
    go_to,
    read_questions,
    refuse_if_locked,
    render_markdown,
    show_page,
)

router = APIRouter()

NEW = "new"                      # the picker's value for a question that is not saved yet
NO_DRAFT = -1                    # the editor was not filled from a draft
BEHAVIOURS = {"answer": "Answer", "refuse": "Decline", "escalate": "Escalate"}


# ─── The editor's form ──────────────────────────────────────────────────────

class EditorForm(BaseModel):
    """Every field the editor sends. Each name matches a name="..." in golden.html."""
    project: str = "northwind"
    question_id: str = NEW
    question: str = ""
    sources: list[str] = []          # the ticked sections, for example "hr-leave-policy#3"
    ideal_answer: str = ""
    difficulty: str = "easy"
    behaviour: str = "answer"
    evidence: str = ""               # supporting sentences, one per line
    tags: str = ""                   # separated by commas

    # Three fields the page carries unseen. They say where the ideal answer came from.
    draft: int = NO_DRAFT            # the number of the Question helper draft in the editor
    answer_origin: str = "human"     # "human", "llm_draft" or "llm_draft_edited"
    drafted_answer: str = ""         # the answer exactly as the model drafted it


# ─── Open the screen ────────────────────────────────────────────────────────

@router.get("/golden", response_class=HTMLResponse)
def golden_page(request: Request, project: str = "northwind", question: str = NEW,
                draft: int = NO_DRAFT, message: str = ""):
    """Show the screen with a saved question, a draft, or nothing in the editor."""
    chosen_project = find_project(project)
    saved_question = find_question(read_questions(chosen_project), question)
    chosen_draft = find_draft(chosen_project, draft)

    if saved_question:
        form = form_from_question(chosen_project, saved_question)
    elif chosen_draft:
        form = form_from_draft(chosen_project, draft, chosen_draft)
    else:
        form = EditorForm(project=chosen_project.key)

    return show_golden_page(request, form, message=message)


# ─── Button: Save ───────────────────────────────────────────────────────────

@router.post("/golden/save")
def save_question(request: Request, form: Annotated[EditorForm, Form()]):
    """Save the question in the editor, then show the screen again."""
    project = find_project(form.project)
    refuse_if_locked(project)

    problem = what_is_missing(form)
    if problem:
        return show_golden_page(request, form, error=problem)

    questions = read_questions(project)
    is_new = form.question_id == NEW
    question_id = next_id(questions) if is_new else form.question_id

    question = GoldenQuestion(
        id=question_id,
        question=form.question,
        ideal_answer=form.ideal_answer,
        difficulty=form.difficulty,
        expected_sources=form.sources,
        expected_behaviour=form.behaviour,
        evidence=non_empty_lines(form.evidence),
        tags=split_on_commas(form.tags),
        answer_origin=origin_of_answer(form),
    )

    other_questions = [q for q in questions if q.id != question_id]
    save_golden(project.golden_path, other_questions + [question])

    # A draft that has been saved goes back to the Question helper, ready for the next one.
    if form.draft != NO_DRAFT:
        mark_draft_as_saved(project, form.draft, question_id)
        return go_to("/helper", project=project.key, message=f"Saved {question_id}.")

    return go_to("/golden", project=project.key, question=question_id,
                 message=f"Saved {question_id}.")


def origin_of_answer(form: EditorForm) -> str:
    """Who wrote the ideal answer that is about to be saved?

        "human"              you wrote it
        "llm_draft"          a model drafted it and you saved it unchanged
        "llm_draft_edited"   a model drafted it and you changed it

    The Checks panel lists the last two, because the capstone asks for answers
    written by you.
    """
    if form.answer_origin == "human":
        return "human"

    unchanged = form.ideal_answer.strip() == form.drafted_answer.strip()
    if form.answer_origin == "llm_draft" and unchanged:
        return "llm_draft"
    return "llm_draft_edited"


def mark_draft_as_saved(project: Project, draft_number: int, question_id: str) -> None:
    """Write the new question's id on the draft, so the Question helper shows it as added."""
    path = drafts_path(project.golden_path)
    draft_set = load_drafts(path)

    if 0 <= draft_number < len(draft_set.drafts):
        draft_set.drafts[draft_number].saved_as = question_id
        save_drafts(path, draft_set)


def what_is_missing(form: EditorForm) -> str:
    """Return the reason this question cannot be saved yet, or "" if it can."""
    if not form.question.strip():
        return "Write the question first."

    should_be_answered = form.behaviour == "answer"
    if should_be_answered and not form.sources:
        return ("Tick where the answer lives, or mark the question as one to "
                "decline or escalate.")

    return ""


# ─── Button: Delete ─────────────────────────────────────────────────────────

@router.post("/golden/delete")
def delete_question(form: Annotated[EditorForm, Form()]):
    """Remove the open question from the set."""
    project = find_project(form.project)
    refuse_if_locked(project)

    remaining = [q for q in read_questions(project) if q.id != form.question_id]
    save_golden(project.golden_path, remaining)

    return go_to("/golden", project=project.key, question=NEW,
                 message=f"Deleted {form.question_id}.")


# ─── Drawing the page ───────────────────────────────────────────────────────

def show_golden_page(request: Request, form: EditorForm, message: str = "", error: str = ""):
    """Collect everything golden.html displays, then fill in the template."""
    project = find_project(form.project)
    documents = load_corpus(project.corpus_dir)
    questions = read_questions(project)

    issues = check_golden(questions, documents)
    issues = sorted(issues, key=lambda issue: issue.level)          # "fix" before "note"
    number_to_fix = sum(issue.level == "fix" for issue in issues)

    coverage_rows = coverage(questions, documents)
    coverage_rows = sorted(coverage_rows, key=lambda row: row["questions"])  # least covered first

    page = {
        # the headline
        "tiles": headline_tiles(questions),
        "message": message,
        "error": error,
        # the picker and the editor
        "questions": questions,
        "form": form,
        "new": NEW,
        "difficulties": DIFFICULTIES,
        "behaviours": BEHAVIOURS,
        "no_draft": NO_DRAFT,
        # the source reader
        "reader_documents": reader_documents(documents),
        # the three tables at the bottom
        "issues": issues,
        "number_to_fix": number_to_fix,
        "coverage_rows": coverage_rows,
        "question_rows": question_rows(questions, documents),
    }
    return show_page(request, "golden.html", project, page)


def headline_tiles(questions: list[GoldenQuestion]) -> list[dict]:
    """The four numbers at the top: questions written, and how many of each difficulty."""
    total_wanted = sum(MIX.values())
    tiles = [{
        "label": "Questions",
        "have": len(questions),
        "wanted": total_wanted,
        "hover": HELP_CARDS["concept.golden-set"]["short"],
    }]

    for difficulty in DIFFICULTIES:
        have = sum(question.difficulty == difficulty for question in questions)
        tiles.append({
            "label": difficulty.capitalize(),
            "have": have,
            "wanted": MIX[difficulty],
            "hover": HELP_CARDS["golden.difficulty"]["short"],
        })

    return tiles


def reader_documents(documents: list[Document]) -> list[dict]:
    """The documents as the reader shows them: each section with a tick box and its text."""
    # all_sources gives each section a readable label:
    #     "hr-leave-policy#3"  →  "hr-leave-policy#3 · Notice periods"
    chip_labels = all_sources(documents)

    shown = []
    for document in documents:
        sections = []
        for section in document.sections:
            ref = f"{document.doc_id}#{section.id}"
            section_text = document.text[section.start:section.end]
            sections.append({
                "ref": ref,
                "label": f"{section.id} · {section.title}",
                "chip_label": chip_labels[ref],
                "html": render_markdown(without_heading(section_text)),
            })
        shown.append({"doc_id": document.doc_id, "title": document.title, "sections": sections})

    return shown


def without_heading(section_text: str) -> str:
    """Drop the section's own heading line: the reader shows the title beside the tick box."""
    first_line, _, rest = section_text.lstrip().partition("\n")
    if first_line.startswith("#"):
        return rest
    return section_text


def question_rows(questions: list[GoldenQuestion], documents: list[Document]) -> list[dict]:
    """One row per question for the "All questions" table."""
    rows = []
    for question in questions:
        facts = describe(question, documents)
        rows.append({
            "id": question.id,
            "question": question.question,
            "difficulty": question.difficulty or "",
            "kind": facts["kind"],
            "documents": facts["documents"],
            "word_overlap": facts["word_overlap"],
            "table": "yes" if facts["source_has_table"] else "",
            "answer_written": answer_written(question),
        })
    return rows


def answer_written(question: GoldenQuestion) -> str:
    """The "Answer written" column: is there an ideal answer, and did a model draft it?"""
    if not question.ideal_answer.strip():
        return "no"
    if question.answer_origin == "llm_draft":
        return "model's draft"
    if question.answer_origin == "llm_draft_edited":
        return "model's draft, edited"
    return "yes"


# ─── Small helpers ──────────────────────────────────────────────────────────

def find_question(questions: list[GoldenQuestion], question_id: str) -> GoldenQuestion | None:
    for question in questions:
        if question.id == question_id:
            return question
    return None


def form_from_question(project: Project, question: GoldenQuestion) -> EditorForm:
    """Fill the editor from a saved question."""
    tags_without_difficulty = [tag for tag in question.tags if tag.lower() not in DIFFICULTIES]

    return EditorForm(
        project=project.key,
        question_id=question.id,
        question=question.question,
        sources=question.expected_sources,
        ideal_answer=question.ideal_answer,
        difficulty=question.difficulty or "easy",
        behaviour=question.expected_behaviour,
        evidence="\n".join(question.evidence),
        tags=", ".join(tags_without_difficulty),
        answer_origin=question.answer_origin,
        # Only an unchanged draft can still be compared with what the model wrote.
        drafted_answer=question.ideal_answer if question.answer_origin == "llm_draft" else "",
    )


def find_draft(project: Project, draft_number: int) -> Draft | None:
    """The Question helper draft with this number, or None if there is no such draft."""
    drafts = load_drafts(drafts_path(project.golden_path)).drafts
    if 0 <= draft_number < len(drafts):
        return drafts[draft_number]
    return None


def form_from_draft(project: Project, draft_number: int, draft: Draft) -> EditorForm:
    """Fill the editor from a draft. Nothing is saved until Save is pressed."""
    return EditorForm(
        project=project.key,
        question=draft.question,
        sources=draft.sources,
        ideal_answer=draft.ideal_answer,
        difficulty=draft.difficulty,
        behaviour=draft.behaviour,
        evidence="\n".join(draft.evidence),
        draft=draft_number,
        answer_origin="llm_draft",
        drafted_answer=draft.ideal_answer,
    )


def non_empty_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip()]


def split_on_commas(text: str) -> list[str]:
    return [part for part in text.split(",") if part.strip()]

