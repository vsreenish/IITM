"""shared.py — what every page of the workbench uses.

    show_page           fill in a template and send it to the browser
    find_project        the project named in the address, or "404 Not Found"
    refuse_if_locked    stop a button from changing a golden set that is fixed
    HELP_CARDS          the text behind every "?"
    address             build a link such as /run?project=fixture&run=3f2a
    run_name            how a run is named in a dropdown
"""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlencode

import mistune
from fastapi import HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from src.eval.golden import GoldenQuestion, load_golden
from src.workbench.help import load_help
from src.workbench.projects import Project, projects
from src.workbench.records import RunManifest
from src.workbench.runstore import RunStore

WEB_FOLDER = Path(__file__).parent

# The screens, in the order the sidebar lists them: (name, address).
SCREENS = [
    ("Project", "/project"),
    ("Golden set", "/golden"),
    ("Question helper", "/helper"),
    ("Run", "/run"),
    ("Compare and decide", "/compare"),
]

templates = Jinja2Templates(directory=WEB_FOLDER / "templates")

# Turns Markdown text into HTML. Used for the documents and for the help cards.
render_markdown = mistune.create_markdown(plugins=["table"])


# ─── Sending a page ─────────────────────────────────────────────────────────

def show_page(request: Request, template_name: str, project: Project, page: dict):
    """Fill in a template with the values in `page` and send it to the browser.

    The frame around every page (templates/base.html) needs a few values of its
    own. They are added here, so no page has to remember them.
    """
    page["projects"] = list(projects().values())    # for the project dropdown
    page["project"] = project
    page["screens"] = SCREENS                       # for the links in the sidebar
    page["this_screen"] = this_screen(request)      # the link to show as "you are here"
    page["help"] = HELP_CARDS                       # for every "?"
    return templates.TemplateResponse(request, template_name, page)


def this_screen(request: Request) -> str:
    """The address of the screen a request belongs to: "/golden" for /golden/save too."""
    for name, link in SCREENS:
        if request.url.path.startswith(link):
            return link
    return SCREENS[0][1]


def go_to(path: str, **values):
    """After a button has done its work, send the browser to a page with a normal GET.

    Refreshing that page then reloads it. It does not repeat the button's work.
    """
    return RedirectResponse(address(path, **values), status_code=303)


def address(path: str, **values) -> str:
    """address("/run", project="fixture", run="3f2a")  →  "/run?project=fixture&run=3f2a" """
    given = {name: value for name, value in values.items() if value not in ("", None)}
    if not given:
        return path
    return path + "?" + urlencode(given)


# ─── Projects and their golden sets ─────────────────────────────────────────

def find_project(key: str) -> Project:
    known = projects()
    if key not in known:
        raise HTTPException(status_code=404, detail=f"No project called '{key}'")
    return known[key]


def refuse_if_locked(project: Project) -> None:
    """A locked golden set can be read but not changed (the tests depend on the fixture)."""
    if project.locked:
        raise HTTPException(status_code=403,
                            detail="This golden set is fixed and cannot be edited.")


def read_questions(project: Project) -> list[GoldenQuestion]:
    """The saved golden set, or an empty list if nothing has been saved yet."""
    if not project.golden_path.exists():
        return []
    return load_golden(project.golden_path)


# ─── Runs ───────────────────────────────────────────────────────────────────

def runs_of(store: RunStore, project: Project) -> list[RunManifest]:
    """The manifests of this project's runs, newest first."""
    manifests = [run["manifest"] for run in store.list_runs()]
    return [manifest for manifest in manifests if manifest.project == project.key]


def run_name(manifest: RunManifest) -> str:
    """ "baseline · 3f2a9c01de · 2026-12-26 10:15" """
    made_at = manifest.created_at[:16].replace("T", " ")
    return f"{manifest.label} · {manifest.run_id} · {made_at}"


# ─── The text behind every "?" ──────────────────────────────────────────────

def build_help_cards() -> dict[str, dict]:
    """For every help entry: a title, one line for hovering, and the full card as HTML."""
    cards = {}
    for key, entry in load_help().items():
        cards[key] = {
            "title": entry.title,
            "short": entry.short,
            "html": render_markdown(entry.card),
        }
    return cards


HELP_CARDS = build_help_cards()     # read once, when the server starts


def help_title(key: str, fallback: str) -> str:
    """The title of a help entry, used as a label on screen. `fallback` if there is no entry."""
    if key in HELP_CARDS:
        return HELP_CARDS[key]["title"]
    return fallback
