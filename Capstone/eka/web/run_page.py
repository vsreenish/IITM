"""run_page.py — the Run screen: choose a method for each stage, make a run, read its numbers.

    GET  /run?project=fixture                     open the screen with the default settings
    GET  /run?project=fixture&copy_from=3f2a      ... with the settings of an earlier run
    GET  /run?project=fixture&run=3f2a            ... showing the result of a run
    POST /run/start                               the Run button
    POST /run/embeddings/delete                   the Delete button of the embedding cache

The form has one row per pipeline stage. Its fields are named after the stage,
the method and the setting:

    chunk.method = "fixed"          the method chosen for the chunk stage
    chunk.fixed.size = "200"        one setting of that method

Filled-in template: templates/run.html
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from src.eval.kpi import SUPPORTING, find_kpi, headline, kpi_counts, snapshot
from src.pipeline.llm import find_model, has_key, load_models
from src.rag.embedding_cache import EmbeddingCache
from src.workbench.config import PipelineConfig, StageChoice, offline_config
from src.workbench.menu import STAGES, Method, find_method, methods_of
from src.workbench.projects import Project, embedding_cache_db, results_db
from src.workbench.records import RunManifest, RunRecord
from src.workbench.runner import run_pipeline
from src.workbench.runstore import RunStore
from web.shared import (
    HELP_CARDS,
    find_project,
    go_to,
    help_title,
    read_questions,
    run_name,
    runs_of,
    show_page,
)

router = APIRouter()

DEFAULTS = "defaults"       # the "Copy settings from" value that means "the default settings"

# The four numbers shown large at the top of a run's result.
HEADLINE_KPIS = ["task_success_rate", "retrieval_hit_rate", "cost_per_query_usd", "latency_p95_ms"]


# ─── Open the screen ────────────────────────────────────────────────────────

@router.get("/run", response_class=HTMLResponse)
def run_page(request: Request, project: str = "northwind", copy_from: str = "",
             run: str = "", question: str = "", message: str = ""):
    """Show the form, and under it the result of the run named in the address (if any)."""
    chosen_project = find_project(project)

    with RunStore(results_db()) as store:
        run_to_copy = load_run_or_none(store, copy_from)
        run_to_show = load_run_or_none(store, run)

    # Which settings does the form start with?
    if copy_from == DEFAULTS:
        choices = offline_config().written_out()
    elif run_to_copy:
        choices = run_to_copy.manifest.config
    elif run_to_show:
        choices = run_to_show.manifest.config       # the settings that made the result below
    else:
        choices = offline_config().written_out()

    return show_run_page(request, chosen_project, choices, run_id=run, question_id=question,
                         message=message)


# ─── Button: Run ────────────────────────────────────────────────────────────

@router.post("/run/start")
async def start_run(request: Request):
    """Make a run with the settings in the form, then show its result.

    This function is "async" because the form's fields are not known in advance
    (they depend on the methods chosen), so the form is read with
    "await request.form()" instead of a fixed form model.
    """
    form = await request.form()
    project = find_project(form.get("project", "northwind"))
    label = form.get("label", "").strip()

    # Step 1: read what was chosen for each stage.
    choices = choices_from_form(form)

    # Step 2: refuse settings that cannot be used, showing the form again as it was typed.
    problem = what_is_wrong(choices)
    if not read_questions(project):
        problem = "This project has no golden set yet, so there is nothing to measure against."
    if problem:
        return show_run_page(request, project, choices, label=label, error=problem)

    # Step 3: make the run. The page waits until it is finished.
    # A run that stops part-way (the model refused the key, the network is down)
    # records nothing; the form is shown again with what went wrong.
    config = PipelineConfig(stages={stage: StageChoice(**choice)
                                    for stage, choice in choices.items()})
    try:
        with RunStore(results_db()) as store:
            record = run_pipeline(config, project.corpus_dir, project.golden_path,
                                  label or "untitled", store=store, project=project.key)
    except Exception as failure:
        stopped = f"The run stopped and nothing was recorded. {type(failure).__name__}: {failure}"
        return show_run_page(request, project, choices, label=label, error=stopped)

    # Step 4: send the browser to the page that shows the result.
    return go_to("/run", project=project.key, run=record.manifest.run_id)


def choices_from_form(form) -> dict:
    """What the form says for each stage, exactly as typed.

        {"chunk": {"method": "fixed", "settings": {"size": "200", "overlap": "20"}}, ...}
    """
    choices = {}

    for stage in STAGES:
        try:
            method = find_method(stage, form.get(f"{stage}.method", ""))
        except KeyError as error:
            raise HTTPException(status_code=400, detail=str(error)) from None

        settings = {}
        for name, field in method.settings_class.model_fields.items():
            field_name = f"{stage}.{method.name}.{name}"

            if field.annotation is bool:
                # A tick box that is not ticked is not sent at all.
                settings[name] = field_name in form
            elif field_name in form:
                settings[name] = form[field_name]

        choices[stage] = {"method": method.name, "settings": settings}

    return choices


def what_is_wrong(choices: dict) -> str:
    """Return why these settings cannot be used, or "" if they can.

    Each method's settings class checks its own values (see FixedSettings in
    src/rag/chunker.py for an example). Here its complaint is put into words.
    """
    for stage in STAGES:
        method = find_method(stage, choices[stage]["method"])

        try:
            settings = method.settings_class(**choices[stage]["settings"])
        except ValidationError as error:
            reasons = []
            for one_error in error.errors():
                setting_name = " ".join(str(part) for part in one_error["loc"])
                reason = one_error["msg"].removeprefix("Value error, ")
                reasons.append(f"{setting_name}: {reason}" if setting_name else reason)

            stage_title = help_title(f"stage.{stage}", stage)
            return f"These settings cannot be used. {stage_title}: " + "; ".join(reasons)

        # A hosted model can only be called with its API key.
        key_name = key_needed(method, settings)
        if key_name and not has_key(key_name):
            method_title = help_title(method.key, method.name)
            return f"{key_name} is not in the .env file, so {method_title} cannot be used."

    return ""


def key_needed(method: Method, settings) -> str:
    """The .env entry a method needs to call its model, or "" if it calls none.

    A method either names its key itself, or has a "model" setting; then the
    key is the one models.yaml gives for that model.
    """
    if method.needs_key:
        return method.needs_key

    model = find_model(getattr(settings, "model", ""))
    return model.key if model else ""


# ─── Button: Delete (embedding cache) ───────────────────────────────────────

@router.post("/run/embeddings/delete")
def delete_embeddings(project: Annotated[str, Form()], embedder: Annotated[str, Form()],
                      run: Annotated[str, Form()] = ""):
    """Delete every kept embedding of one embedder. The next run that needs them makes them again."""
    chosen_project = find_project(project)

    with EmbeddingCache(embedding_cache_db()) as cache:
        how_many = cache.delete(embedder)

    return go_to("/run", project=chosen_project.key, run=run,
                 message=f"Deleted {how_many:,} kept embeddings.")


# ─── Drawing the page ───────────────────────────────────────────────────────

def show_run_page(request: Request, project: Project, choices: dict, label: str = "",
                  error: str = "", run_id: str = "", question_id: str = "", message: str = ""):
    """Collect everything run.html displays, then fill in the template."""
    with RunStore(results_db()) as store:
        earlier_runs = runs_of(store, project)
        run_to_show = load_run_or_none(store, run_id)

    with EmbeddingCache(embedding_cache_db()) as cache:
        kept_embeddings = cache.summary()
    for line in kept_embeddings:
        line["size"] = readable_size(line["bytes"])

    page = {
        "message": message,
        # the form
        "label": label,
        "error": error,
        "defaults": DEFAULTS,
        "earlier_runs": [{"id": manifest.run_id, "name": run_name(manifest)}
                         for manifest in earlier_runs],
        "stages": stage_rows(choices),
        "has_golden_set": bool(read_questions(project)),
        # the result under the form
        "result": run_result(run_to_show, question_id) if run_to_show else None,
        # the embedding cache, at the foot of the page
        "kept_embeddings": kept_embeddings,
    }
    return show_page(request, "run.html", project, page)


def stage_rows(choices: dict) -> list[dict]:
    """One row per stage: its methods, and the controls for each method's settings."""
    rows = []

    for stage in STAGES:
        chosen_method = choices[stage]["method"]

        methods = []
        for method in methods_of(stage):
            # The chosen method shows the values given. Any other method shows its defaults.
            is_chosen = method.name == chosen_method
            values = choices[stage]["settings"] if is_chosen else {}
            controls = setting_controls(method, values)

            methods.append({
                "name": method.name,
                "title": help_title(method.key, method.name),
                "help_key": method.key,
                "controls": controls,
                "changed": changed_from_default(controls),
            })

        rows.append({
            "stage": stage,
            "title": help_title(f"stage.{stage}", stage),
            "help_key": f"stage.{stage}",
            "chosen_method": chosen_method,
            "methods": methods,
        })

    return rows


def setting_controls(method: Method, values: dict) -> list[dict]:
    """One control per setting of a method.

    The kind of control and its limits are read from the method's settings
    class. For   size: int = Field(500, ge=50, le=5000)   that gives a number
    box from 50 to 5000 that starts at 500. A setting called "model" is a
    dropdown of the chat models listed in models.yaml.
    """
    controls = []

    for name, field in method.settings_class.model_fields.items():
        help_key = f"{method.key}.{name}"

        options = []
        if name == "model":
            kind = "select"                 # a dropdown of the chat models in models.yaml
            options = [model.name for model in load_models()]
        elif field.annotation is bool:
            kind = "checkbox"
        elif field.annotation in (int, float):
            kind = "number"
        else:
            kind = "text"

        controls.append({
            "field_name": f"{method.stage}.{method.name}.{name}",
            "label": help_title(help_key, name),
            "help_key": help_key,
            "kind": kind,
            "options": options,
            "value": values.get(name, field.default),
            "default": field.default,
            "lowest": limit_of(field, "ge"),        # ge = "greater than or equal to"
            "highest": limit_of(field, "le"),       # le = "less than or equal to"
            "step": 1 if field.annotation is int else "any",
        })

    return controls


def limit_of(field, which: str):
    """The lowest ("ge") or highest ("le") value a setting allows. None if it has no such limit."""
    for rule in field.metadata:
        if hasattr(rule, which):
            return getattr(rule, which)
    return None


def changed_from_default(controls: list[dict]) -> str:
    """ "Chunk size: 200 · Overlap: 20" for the settings that differ from their defaults."""
    changed = []
    for control in controls:
        if not same_value(control["value"], control["default"]):
            changed.append(f"{control['label']}: {control['value']}")
    return " · ".join(changed)


def same_value(one, other) -> bool:
    """True when two setting values are equal. 5, 5.0 and "5" all count as the same number."""
    try:
        return float(one) == float(other)
    except (TypeError, ValueError):
        return str(one) == str(other)


# ─── The result of a run ────────────────────────────────────────────────────

def run_result(record: RunRecord, opened_question_id: str) -> dict:
    """What the page shows about one run: tiles, the KPI snapshot, and a row per question."""
    counts = kpi_counts(record.results)

    tiles = []
    for key in HEADLINE_KPIS:
        kpi = find_kpi(key)
        big_line, small_line = headline(kpi, record.kpis[key], counts.get(key))
        tiles.append({
            "label": kpi.label,
            "big": big_line,
            "small": small_line or "",
            "hover": HELP_CARDS[f"metric.{key}"]["short"],
        })

    question_rows = []
    opened_question = None
    for result in record.results:
        if result.question_id == opened_question_id:
            opened_question = result

        evidence_found = {True: "yes", False: "no", None: "n/a"}[result.hit_section]
        top_score = round(result.retrieved[0].score, 3) if result.retrieved else ""

        question_rows.append({
            "id": result.question_id,
            "question": result.question,
            "correct": "yes" if result.correct else "no",
            "evidence_found": evidence_found,
            "declined": "yes" if result.abstained else "",
            "top_score": top_score,
            "latency_ms": result.latency_ms,
            "retries": result.retries,
            "error": result.error or "",
        })

    return {
        "manifest": record.manifest,
        "built_or_reused": built_or_reused(record.manifest),
        "tiles": tiles,
        "kpi_rows": snapshot(record),                           # the course's eight-row table
        "supporting_rows": snapshot(record, SUPPORTING),
        "question_rows": question_rows,
        "opened_question": opened_question,
    }


def built_or_reused(manifest: RunManifest) -> dict:
    """What building the index took in this run: one row for each of the first three stages.

    A run made before embeddings were kept (2026-12-27) recorded no counts.
    It built everything, so that is what is shown for it.
    """
    stats = manifest.index_stats
    chunks = stats["n_chunks"]
    reused = stats.get("embeddings_reused", 0)
    built = stats.get("embeddings_built", chunks)
    store = stats.get("store", "built")

    embedding_work = f"{reused:,} reused · {built:,} built · ${manifest.index_cost_usd:.6f}"

    rows = []
    for stage, work in (("chunk", f"{chunks:,} chunks"),
                        ("embed", embedding_work),
                        ("store", store.capitalize())):
        method_name = manifest.config[stage]["method"]
        rows.append({
            "stage": help_title(f"stage.{stage}", stage),
            "method": help_title(f"{stage}.{method_name}", method_name),
            "work": work,
        })

    return {"reused": reused, "built": built, "rows": rows}


def readable_size(size_in_bytes: int) -> str:
    """ "640 bytes", "12.3 KB" or "4.1 MB" """
    if size_in_bytes < 1024:
        return f"{size_in_bytes} bytes"
    if size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    return f"{size_in_bytes / (1024 * 1024):.1f} MB"


def load_run_or_none(store: RunStore, run_id: str) -> RunRecord | None:
    """The run with this id, or None if the id is empty or unknown."""
    if not run_id or run_id == DEFAULTS:
        return None
    try:
        return store.load_run(run_id)
    except KeyError:
        return None
