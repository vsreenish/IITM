"""compare_page.py — the Compare and decide screen: two runs side by side.

    GET  /compare?project=fixture&a=3f2a&b=9c01     compare baseline A with candidate B
    POST /compare/decide                            the "Record decision" button

It shows, top to bottom:

    cautions                 anything that makes the comparison less than fair
    what was changed         between run A and run B
    four headline numbers    run B's value, and how far it moved from run A
    all numbers              every KPI in both runs
    per question             which questions were fixed, and which broke
    record a decision        which run you keep, and why
    decisions recorded       the decisions made so far

Filled-in template: templates/compare.html
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.eval.kpi import find_kpi, headline
from src.workbench.compare import Comparison, compare
from src.workbench.export import export_evidence
from src.workbench.menu import STAGES
from src.workbench.projects import evidence_dir, relative, results_db
from src.workbench.runstore import RunStore
from web.shared import HELP_CARDS, find_project, go_to, help_title, run_name, runs_of, show_page

router = APIRouter()

# The four numbers shown large (the same four as on the Run screen).
HEADLINE_KPIS = ["task_success_rate", "retrieval_hit_rate", "cost_per_query_usd", "latency_p95_ms"]


class DecisionForm(BaseModel):
    """Every field the "Record a decision" form sends.

    Each name matches a name="..." in compare.html.
    """
    project: str = "northwind"
    a: str = ""                 # the id of the baseline run
    b: str = ""                 # the id of the candidate run
    stage: str = ""             # the stage the decision is about
    question: str = ""          # what was being decided
    chosen: str = ""            # the id of the run that is kept
    reason: str = ""
    revisit_when: str = ""


# ─── Open the screen ────────────────────────────────────────────────────────

@router.get("/compare", response_class=HTMLResponse)
def compare_page(request: Request, project: str = "northwind", a: str = "", b: str = "",
                 message: str = ""):
    form = DecisionForm(project=project, a=a, b=b)
    return show_compare_page(request, form, message=message)


# ─── Button: Record decision ────────────────────────────────────────────────

@router.post("/compare/decide")
def record_decision(request: Request, form: Annotated[DecisionForm, Form()]):
    """Save which run was chosen and why, and write the evidence table for it."""
    project = find_project(form.project)

    if not form.question.strip() or not form.reason.strip():
        problem = "A decision needs both the question and the reason."
        return show_compare_page(request, form, error=problem)

    if form.chosen not in (form.a, form.b):
        raise HTTPException(status_code=400, detail="The chosen run must be run A or run B.")
    rejected_run = form.b if form.chosen == form.a else form.a

    with RunStore(results_db()) as store:
        try:
            decision_number = store.add_decision(
                stage=form.stage,
                question=form.question.strip(),
                chosen_run=form.chosen,
                rejected_runs=[rejected_run],
                reason=form.reason,
                revisit_when=form.revisit_when,
            )
        except KeyError as error:
            raise HTTPException(status_code=400, detail=str(error)) from None

        evidence_file = export_evidence(store, decision_number, evidence_dir())

    message = f"Decision {decision_number} recorded. Evidence table: {relative(evidence_file)}"
    return go_to("/compare", project=project.key, a=form.a, b=form.b, message=message)


# ─── Drawing the page ───────────────────────────────────────────────────────

def show_compare_page(request: Request, form: DecisionForm, message: str = "", error: str = ""):
    """Collect everything compare.html displays, then fill in the template."""
    project = find_project(form.project)

    comparison = None
    notice = ""         # why there is nothing to compare, when there is not

    with RunStore(results_db()) as store:
        runs = runs_of(store, project)                      # newest first
        run_ids = [manifest.run_id for manifest in runs]
        decisions = [decision for decision in store.list_decisions()
                     if decision.chosen_run in run_ids]

        # Until two runs are named in the address: A is the run before last, B is the last.
        a_id = form.a if form.a in run_ids else (run_ids[1] if len(run_ids) > 1 else "")
        b_id = form.b if form.b in run_ids else (run_ids[0] if run_ids else "")

        if len(runs) < 2:
            notice = "Two runs are needed for a comparison. Make them on the Run screen."
        elif a_id == b_id:
            notice = "Choose two different runs."
        else:
            try:
                comparison = compare(store.load_run(a_id), store.load_run(b_id))
            except ValueError as refusal:
                error = str(refusal)        # for example: an offline run against a live run

    run_choices = [{"id": manifest.run_id, "name": run_name(manifest)} for manifest in runs]
    run_a = [choice for choice in run_choices if choice["id"] == a_id]
    run_b = [choice for choice in run_choices if choice["id"] == b_id]

    page = {
        "message": message,
        "error": error,
        "notice": notice,
        # the two dropdowns
        "runs": run_choices,
        "a_id": a_id,
        "b_id": b_id,
        "runs_compared": run_a + run_b,         # for the "Chosen run" choice: A, then B
        # the comparison
        "comparison": comparison,
        "tiles": headline_tiles(comparison) if comparison else [],
        "question_rows": changed_questions_first(comparison) if comparison else [],
        # the decision form
        "form": form,
        "stages": [{"stage": stage, "title": help_title(f"stage.{stage}", stage)}
                   for stage in STAGES],
        "stage_chosen": form.stage or first_stage_that_differs(comparison),
        "run_chosen": form.chosen or a_id,
        "decisions": decisions,
    }
    return show_page(request, "compare.html", project, page)


def headline_tiles(comparison: Comparison) -> list[dict]:
    """The four large numbers: run B's value, with the change from run A under it."""
    rows = {row.key: row for row in comparison.kpis}

    tiles = []
    for key in HEADLINE_KPIS:
        row = rows[key]
        big_line, _ = headline(find_kpi(key), row.b, row.b_count)

        # The change is shown only when one run is better: green if that is B, red if it is A.
        if row.better == "b":
            change, colour = row.delta_text, "good"
        elif row.better == "a":
            change, colour = row.delta_text, "bad"
        else:
            change, colour = "", ""

        tiles.append({
            "label": row.label,
            "big": big_line,
            "change": change,
            "colour": colour,
            "hover": HELP_CARDS[f"metric.{key}"]["short"],
        })
    return tiles


def changed_questions_first(comparison: Comparison) -> list:
    """The per-question rows, with the questions that were fixed or broke at the top."""
    return sorted(comparison.questions, key=lambda row: row.change == "same")


def first_stage_that_differs(comparison: Comparison | None) -> str:
    """The stage a decision is most likely about: the first one that differs between the runs."""
    if comparison and comparison.differing_stages:
        return comparison.differing_stages[0]
    return STAGES[0]
