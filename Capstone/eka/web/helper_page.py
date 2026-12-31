"""helper_page.py — the Question helper screen: have a model draft questions and answers.

    GET  /helper?project=northwind      open the screen
    POST /helper/generate               the "Generate" button

The left half of the screen is the request: which sections to send, to which
model, how many drafts, of which difficulty. The right half lists the drafts
that came back.

A draft is not part of the golden set. "Open in the editor" takes it to the
Golden set screen, where you check it, change it and save it:

    /golden?project=northwind&draft=2

The drafts, and the request that made them, are kept in a file beside the
golden set (see section 5 of src/eval/question_helper.py). That is how the
screen can show the same ticks again when you come back to it.

Filled-in template: templates/helper.html
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.eval.golden import DIFFICULTIES, document_ids, source_text
from src.eval.question_helper import (
    STAND_IN,
    Draft,
    DraftSet,
    draft_live,
    draft_offline,
    drafts_path,
    load_drafts,
    save_drafts,
    share_out,
)
from src.ingest.loaders import load_corpus
from src.pipeline.calls import CallRecorder
from src.pipeline.cost import PRICES
from src.pipeline.llm import OpenAIChat, find_model, load_models
from src.rag.types import Document
from web.shared import find_project, go_to, read_questions, refuse_if_locked, show_page

router = APIRouter()

MOST_DRAFTS = 20                 # the most drafts one request may ask for
SECONDS_TO_WAIT = 180            # a request with many documents takes a while to answer

# What the three tick boxes say. The meanings are the Milestone 1 guide's.
DIFFICULTY_LABELS = {
    "easy": "Easy · one document",
    "medium": "Medium · combines documents",
    "hard": "Hard · the documents cannot fully answer",
}

# How the result of checking a draft's supporting sentence is worded.
QUOTE_LABELS = {
    "found": "quote found in source",
    "not found": "quote NOT found in source",
    "none": "no quote to check",
}

# The colour of that label: green, red, or plain grey (see .badge in style.css).
QUOTE_COLOURS = {"found": "good", "not found": "bad", "none": ""}


# ─── The request form ───────────────────────────────────────────────────────

class HelperForm(BaseModel):
    """Every field the screen sends. Each name matches a name="..." in helper.html."""
    project: str = "northwind"
    sections: list[str] = []         # the ticked sections, for example "hr-leave-policy#3"
    model: str = STAND_IN
    how_many: int = 5
    difficulties: list[str] = []     # the ticked difficulties


# ─── Open the screen ────────────────────────────────────────────────────────

@router.get("/helper", response_class=HTMLResponse)
def helper_page(request: Request, project: str = "northwind", message: str = ""):
    """Show the screen as the last request left it."""
    chosen_project = find_project(project)
    last = load_drafts(drafts_path(chosen_project.golden_path))

    form = HelperForm(
        project=chosen_project.key,
        sections=last.sections,
        model=last.model,
        how_many=last.how_many,
        difficulties=last.difficulties,
    )
    return show_helper_page(request, form, message=message)


# ─── Button: Generate ───────────────────────────────────────────────────────

@router.post("/helper/generate")
def generate_drafts(request: Request, form: Annotated[HelperForm, Form()]):
    """Send the ticked sections to the chosen model, and keep the drafts it writes."""
    project = find_project(form.project)
    refuse_if_locked(project)

    # Step 1: the text of every ticked section.
    documents = load_corpus(project.corpus_dir)
    passages = {}
    for ref in form.sections:
        passage = source_text(documents, ref)
        if passage:
            passages[ref] = passage

    # Step 2: stop here if the request cannot be carried out.
    problem = what_is_wrong(form, passages)
    if problem:
        return show_helper_page(request, form, error=problem)

    # Step 3: get the drafts.
    already_written = [question.question for question in read_questions(project)]
    try:
        if form.model == STAND_IN:
            drafts = draft_offline(passages, form.how_many)
            cost = 0.0
        else:
            wanted = share_out(form.how_many, possible_difficulties(form, passages))
            model = find_model(form.model)
            client = OpenAIChat(timeout=SECONDS_TO_WAIT, key_name=model.key,
                                base_url=model.base_url)
            recorder = CallRecorder()      # records the model call and what it cost
            drafts = draft_live(passages, wanted, client, recorder, model.name, already_written)
            cost = sum(call.cost_usd for call in recorder.calls)
    except Exception as error:
        return show_helper_page(request, form, error=f"Could not get drafts: {error}")

    # Step 4: keep the drafts and the request. They replace the ones from last time.
    draft_set = DraftSet(
        sections=list(passages),
        model=form.model,
        how_many=form.how_many,
        difficulties=form.difficulties,
        cost_usd=cost,
        drafts=drafts,
    )
    save_drafts(drafts_path(project.golden_path), draft_set)

    return go_to("/helper", project=project.key, message=what_came_back(form, passages, drafts))


def what_is_wrong(form: HelperForm, passages: dict[str, str]) -> str:
    """Return the reason this request cannot be sent, or "" if it can."""
    if not passages:
        return "Tick at least one section to send."

    if not 1 <= form.how_many <= MOST_DRAFTS:
        return f"Ask for between 1 and {MOST_DRAFTS} drafts."

    if form.model == STAND_IN:
        return ""               # the stand-in needs no key and writes easy drafts only

    model = find_model(form.model)
    if model is None:
        return f"'{form.model}' is not listed in models.yaml."
    if not model.has_key():
        return f"{model.key} is not in the .env file, so {model.name} cannot be used."

    if not form.difficulties:
        return "Tick at least one difficulty."
    if not possible_difficulties(form, passages):
        return ("A medium question combines documents: "
                "tick sections from at least two documents.")

    return ""


def possible_difficulties(form: HelperForm, passages: dict[str, str]) -> list[str]:
    """The ticked difficulties that these sections allow.

    A medium question needs facts from two documents, so it is left out when
    every ticked section is from the same document.
    """
    only_one_document = len(document_ids(list(passages))) < 2

    possible = []
    for difficulty in form.difficulties:
        if difficulty == "medium" and only_one_document:
            continue
        if difficulty in DIFFICULTIES:
            possible.append(difficulty)
    return possible


def what_came_back(form: HelperForm, passages: dict[str, str], drafts: list[Draft]) -> str:
    """The line shown above the drafts after a request."""
    if not drafts:
        return "No usable drafts came back. Try again, or tick other sections."

    if form.model == STAND_IN:
        return f"{len(drafts)} stand-in drafts: for trying the screen, not for keeping."

    message = f"{len(drafts)} drafts from {form.model}."
    medium_left_out = ("medium" in form.difficulties
                       and "medium" not in possible_difficulties(form, passages))
    if medium_left_out:
        message += " No medium ones: the ticked sections are all from one document."
    return message


# ─── Drawing the page ───────────────────────────────────────────────────────

def show_helper_page(request: Request, form: HelperForm, message: str = "", error: str = ""):
    """Collect everything helper.html displays, then fill in the template."""
    project = find_project(form.project)
    documents = load_corpus(project.corpus_dir)
    draft_set = load_drafts(drafts_path(project.golden_path))

    page = {
        "message": message,
        "error": error,
        # the request (left half)
        "form": form,
        "pick_documents": pick_documents(documents, form.sections),
        "stand_in": STAND_IN,
        "model_choices": model_choices(),
        "most_drafts": MOST_DRAFTS,
        "difficulty_labels": DIFFICULTY_LABELS,
        # the drafts (right half)
        "draft_rows": draft_rows(draft_set),
        "drafts_cost": draft_set.cost_usd,
    }
    return show_page(request, "helper.html", project, page)


def pick_documents(documents: list[Document], ticked_sections: list[str]) -> list[dict]:
    """The documents as the screen lists them: each with its sections and their tick boxes."""
    listed = []

    for document in documents:
        sections = []
        for section in document.sections:
            ref = f"{document.doc_id}#{section.id}"
            section_text = document.text[section.start:section.end]
            sections.append({
                "ref": ref,
                "label": f"{section.id} · {section.title}",
                "words": len(section_text.split()),
                "ticked": ref in ticked_sections,
            })

        listed.append({
            "doc_id": document.doc_id,
            "title": document.title,
            "words": sum(section["words"] for section in sections),
            "sections": sections,
        })

    return listed


def model_choices() -> list[dict]:
    """The models of models.yaml as the dropdown shows them.

    A model whose API key is not in .env is listed, but cannot be chosen.
    """
    choices = []
    for model in load_models():
        price_in, price_out = PRICES[model.name]
        usable = model.has_key()

        label = model.name
        if not usable:
            label += f" (no {model.key} in .env)"

        choices.append({
            "name": model.name,
            "label": label,
            "usable": usable,
            "price_in": price_in,       # dollars per million tokens sent, for the estimate
        })
    return choices


def draft_rows(draft_set: DraftSet) -> list[dict]:
    """One row per draft: the draft itself, and its number in the drafts file."""
    rows = []
    for number, draft in enumerate(draft_set.drafts):
        rows.append({
            "number": number,
            "draft": draft,
            "difficulty": draft.difficulty.capitalize(),
            "sources": ", ".join(draft.sources) or "no source",
            "quote_label": QUOTE_LABELS[draft.quote_check],
            "quote_colour": QUOTE_COLOURS[draft.quote_check],
        })
    return rows
