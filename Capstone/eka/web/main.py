"""main.py — the EKA Workbench: the screens, as web pages.

Run with (from the eka folder):

    uvicorn web.main:app --reload --port 8010

or from any other folder, by saying where the eka folder is:

    uvicorn web.main:app --reload --port 8010 --app-dir C:/REPOS/IITM/Capstone/eka

Open:

    http://localhost:8010

There are five screens, one file each:

    /project    project_page.py    the documents of the project
    /golden     golden_page.py     write the questions and their correct answers
    /helper     helper_page.py     have a model draft questions and answers for you to check
    /run        run_page.py        choose methods and settings, make a run, read its numbers
    /compare    compare_page.py    put two runs side by side and record a decision

How every page works:

    1. The browser asks for an address        GET  /golden?question=q03
    2. FastAPI calls the function for it      golden_page()
    3. That function collects what the page   show_page(...)
       needs and fills in an HTML template    templates/golden.html
    4. A button sends a form back             POST /golden/save
    5. The function saves, then sends the     back to step 1
       browser to the page again

Nothing is remembered between two requests. What you typed travels in the
form. What you saved is in a file: the golden set, or results.db.
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from web import compare_page, golden_page, helper_page, project_page, run_page
from web.shared import WEB_FOLDER

app = FastAPI(title="EKA Workbench")

# The stylesheet and the one script are plain files, served from /static.
app.mount("/static", StaticFiles(directory=WEB_FOLDER / "static"), name="static")

# Each screen keeps its addresses in a "router". Adding the router adds them to the app.
app.include_router(project_page.router)
app.include_router(golden_page.router)
app.include_router(helper_page.router)
app.include_router(run_page.router)
app.include_router(compare_page.router)


@app.get("/")
def home():
    """The bare address opens the first screen."""
    return RedirectResponse("/project")
