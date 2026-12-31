"""The five screens: each one opens, and each button does its work.

The tests drive the pages the way a browser does: GET an address, POST a form.
Everything a page would write (the golden set, results.db, the evidence
folder) is pointed at a throwaway folder first, so the real files are never touched.
"""
import json
import re

import pytest
from fastapi.testclient import TestClient

from src.workbench.config import offline_config
from src.workbench.runstore import RunStore
from web.main import app
from web.shared import HELP_CARDS


@pytest.fixture
def files(tmp_path, monkeypatch):
    """Throwaway places for the golden set, the run store and the evidence tables."""
    monkeypatch.setenv("EKA_GOLDEN_PATH", str(tmp_path / "golden.jsonl"))
    monkeypatch.setenv("EKA_RESULTS_DB", str(tmp_path / "results.db"))
    monkeypatch.setenv("EKA_EVIDENCE_DIR", str(tmp_path / "evidence"))
    return tmp_path


@pytest.fixture
def browser(files):
    return TestClient(app)       # it follows redirects, as a browser does


def text_of(page) -> str:
    """The page with every run of spaces and line breaks made one space, so text can be matched."""
    return re.sub(r"\s+", " ", page.text)


# ─── The frame around every page ────────────────────────────────────────────

@pytest.mark.parametrize("address", ["/project", "/golden", "/helper", "/run", "/compare"])
def test_every_screen_opens_for_both_projects(browser, address):
    for project in ("northwind", "fixture"):
        page = browser.get(address, params={"project": project})
        assert page.status_code == 200
        assert "EKA Workbench" in page.text
        for link in ("/project", "/golden", "/helper", "/run", "/compare"):
            assert f'href="{link}?project={project}"' in page.text, "the sidebar links keep the project"
    assert browser.get(address, params={"project": "nowhere"}).status_code == 404


def test_the_bare_address_opens_the_project_screen(browser):
    page = browser.get("/")
    assert page.url.path == "/project" and "Northwind Ltd" in page.text


def test_every_question_mark_has_its_card(browser):
    """A "?" names its card by id. Each id must be on the page, once, with text from docs/help/."""
    for address in ("/project", "/golden", "/helper", "/run?project=fixture"):
        page = browser.get(address).text
        keys = re.findall(r'popovertarget="help-([^"]+)"', page)
        assert keys, f"{address}: no help buttons found"
        assert len(keys) == len(set(keys)), f"{address}: a help card is on the page twice"
        for key in keys:
            assert key in HELP_CARDS, f"{address}: no help entry for {key}"
            assert f'id="help-{key}"' in page


# ─── Project ────────────────────────────────────────────────────────────────

def test_project_screen_shows_the_corpus_and_its_requirements(browser):
    page = text_of(browser.get("/project"))
    assert "Northwind Ltd (capstone corpus)" in page
    assert "13,599" in page and "None yet" in page, "words in the corpus; no golden questions yet"
    assert "hr-leave-policy" in page and "ops-travel-v2" in page
    assert "Milestone 1 corpus requirements (3 of 3 met)" in page
    assert "hr 6 · it 5 · ops 5" in page

    fixture = text_of(browser.get("/project", params={"project": "fixture"}))
    assert "Test fixture (3 short documents)" in fixture
    assert "Milestone 1 corpus requirements" not in fixture, "the rules apply to the capstone corpus only"
    assert "Full-time employees receive 25 days" in fixture, "the documents are there to read"


# ─── Golden set ─────────────────────────────────────────────────────────────

A_QUESTION = {
    "project": "northwind",
    "question_id": "new",
    "question": "How many days of annual leave do I get?",
    "sources": ["hr-leave-policy#1"],
    "ideal_answer": "Written by hand in the test.",
    "difficulty": "easy",
    "behaviour": "answer",
    "evidence": "",
    "tags": "leave, hr",
}


def saved_questions(files):
    path = files / "golden.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_golden_page_opens_empty(browser):
    page = browser.get("/golden")
    assert "Golden set" in page.text and "0 / 20" in page.text
    assert "A good assistant should" in page.text
    assert "Leave Policy" in page.text, "the documents are there to read"


def test_save_then_open_then_delete(browser, files):
    page = browser.post("/golden/save", data=A_QUESTION)
    assert page.status_code == 200 and "Saved q01." in page.text
    assert "1 / 20" in page.text

    (saved,) = saved_questions(files)
    assert saved["id"] == "q01" and saved["expected_sources"] == ["hr-leave-policy#1"]
    assert saved["tags"] == ["leave", "hr", "easy"] and saved["answer_origin"] == "human"

    page = browser.get("/golden", params={"question": "q01"})
    assert "How many days of annual leave do I get?</textarea>" in page.text
    assert 'value="hr-leave-policy#1"' in page.text
    counted = '<div class="tile-label">Golden questions</div> <div class="tile-value">1</div>'
    assert counted in text_of(browser.get("/project")), "the Project screen counts the question"

    changed = dict(A_QUESTION, question_id="q01", difficulty="medium")
    browser.post("/golden/save", data=changed)
    (saved,) = saved_questions(files)
    assert saved["difficulty"] == "medium", "saving an open question replaces it"

    page = browser.post("/golden/delete", data={"project": "northwind", "question_id": "q01"})
    assert "Deleted q01." in page.text and saved_questions(files) == []


def test_a_question_that_cannot_be_saved_keeps_what_was_typed(browser, files):
    without_sources = dict(A_QUESTION, sources=[])
    page = browser.post("/golden/save", data=without_sources)
    assert "Tick where the answer lives" in page.text
    assert "Written by hand in the test.</textarea>" in page.text
    assert not (files / "golden.jsonl").exists()

    page = browser.post("/golden/save", data=dict(A_QUESTION, question="  "))
    assert "Write the question first." in page.text

    declined = dict(without_sources, behaviour="refuse", difficulty="hard")
    page = browser.post("/golden/save", data=declined)
    assert "Saved q01." in page.text, "a question to decline needs no source"


def test_the_fixture_golden_set_is_read_only(browser):
    page = browser.get("/golden", params={"project": "fixture", "question": "f1"})
    assert page.status_code == 200 and "This set is fixed" in page.text

    refused = browser.post("/golden/save", data=dict(A_QUESTION, project="fixture"))
    assert refused.status_code == 403


# ─── Question helper ────────────────────────────────────────────────────────

A_REQUEST = {
    "project": "northwind",
    "sections": ["hr-leave-policy#1", "hr-leave-policy#2"],
    "model": "stand-in",
    "how_many": "2",
    "difficulties": ["easy", "medium", "hard"],
}


def saved_drafts(files):
    path = files / "golden_drafts.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_helper_page_opens_with_documents_and_models(browser):
    page = text_of(browser.get("/helper"))
    assert "Question helper" in page and "All documents" in page
    assert "Leave Policy" in page and 'name="sections" value="hr-leave-policy#1"' in page
    assert "Stand-in (offline, sends nothing)" in page and "gpt-4o-mini" in page
    assert "Easy · one document" in page and "Hard · the documents cannot fully answer" in page
    assert "None yet." in page and "Generate </button>" in page


def test_generate_keeps_the_drafts_and_the_request(browser, files):
    page = text_of(browser.post("/helper/generate", data=A_REQUEST))
    assert "2 stand-in drafts" in page
    assert page.count('class="link-button"') == 2 and "quote found in source" in page
    assert "Generate again" in page

    # The ticks are still there, so "Generate again" is one press.
    assert 'value="hr-leave-policy#1" data-words="' in page
    assert re.search(r'value="hr-leave-policy#1" data-words="\d+" checked', page)
    assert not re.search(r'value="hr-leave-policy#3" data-words="\d+" checked', page)

    kept = saved_drafts(files)
    assert kept["sections"] == A_REQUEST["sections"] and kept["model"] == "stand-in"
    assert len(kept["drafts"]) == 2 and kept["drafts"][0]["ideal_answer"]
    assert not (files / "golden.jsonl").exists(), "a draft is not part of the golden set"


def test_a_draft_opens_in_the_editor_and_is_saved_from_there(browser, files):
    browser.post("/helper/generate", data=A_REQUEST)
    draft = saved_drafts(files)["drafts"][0]

    editor = browser.get("/golden", params={"draft": "0"}).text
    assert "A draft from the Question helper" in editor
    assert "A model drafted this answer" in editor
    assert 'name="answer_origin" value="llm_draft"' in editor
    assert 'value="hr-leave-policy#1"' in editor and "checked" in editor

    # Save it with the answer put in other words.
    as_sent = {
        "project": "northwind", "question_id": "new", "draft": "0",
        "question": "How many days of annual leave do I get?",
        "sources": draft["sources"], "ideal_answer": "My own wording of the answer.",
        "difficulty": "easy", "behaviour": "answer", "evidence": draft["evidence"][0],
        "answer_origin": "llm_draft", "drafted_answer": draft["ideal_answer"],
    }
    page = browser.post("/golden/save", data=as_sent)
    assert page.url.path == "/helper", "back to the drafts, ready for the next one"
    assert "Saved q01." in page.text and "Added to the golden set as" in page.text
    assert page.text.count('class="link-button"') == 1

    (saved,) = saved_questions(files)
    assert saved["answer_origin"] == "llm_draft_edited"
    assert saved_drafts(files)["drafts"][0]["saved_as"] == "q01"

    checks = text_of(browser.get("/golden"))
    assert "began as a model" in checks and "model&#39;s draft, edited" in checks


def test_the_saved_question_says_who_wrote_its_answer(browser, files):
    browser.post("/helper/generate", data=A_REQUEST)
    draft = saved_drafts(files)["drafts"][1]
    from_the_draft = {
        "project": "northwind", "question_id": "new", "draft": "1",
        "question": "A question", "sources": draft["sources"],
        "ideal_answer": draft["ideal_answer"], "difficulty": "easy", "behaviour": "answer",
        "answer_origin": "llm_draft", "drafted_answer": draft["ideal_answer"],
    }

    # Saved exactly as drafted.
    browser.post("/golden/save", data=from_the_draft)
    (saved,) = saved_questions(files)
    assert saved["answer_origin"] == "llm_draft"

    # Opened again later: the editor still knows what the model wrote.
    editor = browser.get("/golden", params={"question": "q01"}).text
    assert 'name="answer_origin" value="llm_draft"' in editor

    # Changed and saved again.
    changed = dict(from_the_draft, question_id="q01", draft="-1", ideal_answer="Reworded by me.")
    browser.post("/golden/save", data=changed)
    (saved,) = saved_questions(files)
    assert saved["answer_origin"] == "llm_draft_edited"

    # A question written by hand is marked as such.
    browser.post("/golden/save", data=A_QUESTION)
    by_hand = saved_questions(files)[1]
    assert by_hand["answer_origin"] == "human"


def test_a_request_that_cannot_be_sent_is_refused(browser, files, monkeypatch):
    nothing_ticked = text_of(browser.post("/helper/generate", data=dict(A_REQUEST, sections=[])))
    assert "Tick at least one section to send." in nothing_ticked

    too_many = text_of(browser.post("/helper/generate", data=dict(A_REQUEST, how_many="50")))
    assert "Ask for between 1 and 20 drafts." in too_many
    assert not (files / "golden_drafts.json").exists()

    unknown = text_of(browser.post("/helper/generate", data=dict(A_REQUEST, model="no-such-model")))
    assert "is not listed in models.yaml" in unknown

    # A model whose key is missing is shown, but cannot be chosen or used.
    monkeypatch.setenv("OPENAI_API_KEY", "")
    page = text_of(browser.get("/helper"))
    assert "gpt-4o-mini (no OPENAI_API_KEY in .env)" in page
    no_key = text_of(browser.post("/helper/generate", data=dict(A_REQUEST, model="gpt-4o-mini")))
    assert "OPENAI_API_KEY is not in the .env file" in no_key

    locked = browser.post("/helper/generate", data=dict(A_REQUEST, project="fixture"))
    assert locked.status_code == 403


class ScriptedModel:
    """Takes the place of OpenAIChat on the helper page: no real model is called."""
    asked = []

    def __init__(self, **how_to_connect):
        pass

    def chat(self, model, system, user, *, json_mode=False, temperature=0.0):
        ScriptedModel.asked.append(user)
        reply = {"drafts": [
            {"question": "How much holiday do I get each year?",
             "ideal_answer": "Full-time employees get 25 days.",
             "sources": ["hr-leave-policy#1"], "evidence": ["Not a sentence of the policy."],
             "difficulty": "easy", "behaviour": "answer"},
            {"question": "Can I take a sabbatical?", "ideal_answer": "The policy does not say.",
             "sources": [], "evidence": [], "difficulty": "hard", "behaviour": "refuse"},
        ]}
        return json.dumps(reply), 2000, 300


def test_a_model_is_asked_and_its_drafts_are_shown(browser, files, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "a-key-for-the-test")
    monkeypatch.setattr("web.helper_page.OpenAIChat", ScriptedModel)
    ScriptedModel.asked.clear()
    browser.post("/golden/save", data=A_QUESTION)       # one question is already written

    request = dict(A_REQUEST, model="gpt-4o-mini", how_many="4")
    page = text_of(browser.post("/helper/generate", data=request))

    assert "2 drafts from gpt-4o-mini." in page
    assert "No medium ones: the ticked sections are all from one document." in page
    assert "quote NOT found in source" in page and "no quote to check" in page
    # Two requests (easy, hard), each 2000 tokens in and 300 out, at gpt-4o-mini prices.
    assert "These drafts cost $0.0010." in page

    easy_request, hard_request = ScriptedModel.asked
    assert "Write 2 easy drafts." in easy_request and "Write 2 hard drafts." in hard_request, \
        "medium is left out for one document"
    assert "- How many days of annual leave do I get?" in easy_request, "questions already written are sent"
    assert '<passage id="hr-leave-policy#2">' in easy_request

    # The hard draft opens as a question to decline, with no source.
    editor = browser.get("/golden", params={"draft": "1"}).text
    assert 'name="behaviour" value="refuse" checked' in re.sub(r"\s+", " ", editor)


# ─── Run ────────────────────────────────────────────────────────────────────

def run_form(label="baseline", project="fixture", **changes) -> dict:
    """What the browser sends when Run is pressed: the default settings, plus `changes`."""
    form = {"project": project, "label": label}

    for stage, choice in offline_config().written_out().items():
        method = choice["method"]
        form[f"{stage}.method"] = method
        for name, value in choice["settings"].items():
            if value is True:
                form[f"{stage}.{method}.{name}"] = "on"       # a ticked box
            elif value is not False:                           # an unticked box is not sent
                form[f"{stage}.{method}.{name}"] = str(value)

    form.update(changes)
    return form


def make_run(browser, label="baseline", **changes):
    """Press Run; return (the result page, the id of the run it made)."""
    page = browser.post("/run/start", data=run_form(label, **changes))
    assert page.status_code == 200
    return page, page.url.params["run"]


def test_run_page_offers_every_stage_and_method(browser):
    page = text_of(browser.get("/run", params={"project": "fixture"}))
    for title in ("Chunking", "Embedding", "Vector store", "Retrieval", "Answer generation", "Judge"):
        assert title in page
    assert "Fixed-size chunking" in page and "Sentence-aware chunking" in page
    assert 'name="chunk.sentence.size" value="500"' in page, "settings start at their defaults"
    assert 'min="50"' in page and 'max="5000"' in page, "limits come from the settings class"
    assert "Run</button>" in page and "nothing to measure against" not in page
    assert "Changed from default" not in page, "nothing has been changed yet"


def test_no_golden_set_means_no_run(browser):
    page = text_of(browser.get("/run"))        # northwind: nothing written yet
    assert "no golden set yet" in page and 'class="primary" disabled' in page
    refused = text_of(browser.post("/run/start", data=run_form(project="northwind")))
    assert "no golden set yet" in refused


def test_a_run_is_made_recorded_and_shown(browser, files):
    page, run_id = make_run(browser)
    shown = text_of(page)
    assert f"baseline · {run_id}" in shown
    assert "Offline stand-ins: these numbers prove the wiring" in shown
    assert shown.count('class="tile"') == 4 and ">5 / 5<" in shown and ">100%<" in shown

    # The course's KPI snapshot: four columns, eight KPI rows.
    assert "<th>KPI</th><th>Value</th><th>How measured</th><th>Notes</th>" in shown
    assert "Latency P50 / P95" in shown and "205 ms / 205 ms" in shown
    assert "N/A (W13 — no tools yet)" in shown and "N/A (W17 — no HITL yet)" in shown
    assert "Stand-in judge vs ideal answer" in shown and "Source doc in top-3" in shown

    with RunStore(files / "results.db") as store:
        record = store.load_run(run_id)
    assert record.manifest.project == "fixture" and record.manifest.label == "baseline"
    assert record.manifest.config == offline_config().written_out()


def test_a_run_says_what_it_built_and_the_next_one_what_it_reused(browser):
    first, _ = make_run(browser, "first")
    shown = text_of(first)
    built = int(re.search(r"embeddings: 0 reused, (\d+) built", shown).group(1))
    assert built > 0
    assert f"<td>Embedding</td><td>Stand-in embedder (offline)</td><td>0 reused · {built} built · $" in shown
    assert f"<td>Chunking</td><td>Sentence-aware chunking</td><td>{built} chunks</td>" in shown
    assert "<td>Vector store</td><td>In-memory exact search</td><td>Built</td>" in shown

    second, _ = make_run(browser, "second")
    shown = text_of(second)
    assert f"embeddings: {built} reused, 0 built" in shown
    assert f"{built} reused · 0 built · $0.000000" in shown, "a run that reused everything paid nothing"

    keys = re.findall(r'popovertarget="help-([^"]+)"', second.text)
    assert len(keys) == len(set(keys)), "a help card is on the result page twice"
    assert "concept.built-or-reused" in keys and "concept.embedding-cache" in keys


def test_the_embedding_cache_is_listed_and_can_be_deleted(browser):
    empty = text_of(browser.get("/run", params={"project": "fixture"}))
    assert "Embedding cache" in empty and "Nothing is kept yet." in empty

    page, run_id = make_run(browser)
    shown = text_of(page)
    built = int(re.search(r"embeddings: 0 reused, (\d+) built", shown).group(1))
    assert f"<td>fake-hash · delay_ms 5.0, dim 512</td> <td>{built}</td>" in shown
    assert f"Delete these {built}</button>" in shown

    deleted = browser.post("/run/embeddings/delete", data={
        "project": "fixture", "embedder": "fake-hash · delay_ms 5.0, dim 512", "run": run_id})
    shown = text_of(deleted)
    assert f"Deleted {built} kept embeddings." in shown and "Nothing is kept yet." in shown
    assert f"baseline · {run_id}" in shown, "the result stays on the page: deleting loses no results"

    again, _ = make_run(browser, "again")
    assert f"embeddings: 0 reused, {built} built" in text_of(again), "they are made again"


def test_a_hosted_embedder_is_offered_and_needs_its_key(browser, files, monkeypatch):
    page = text_of(browser.get("/run", params={"project": "fixture"}))
    assert "OpenAI text-embedding-3-small" in page and 'value="openai-small"' in page

    # No key: neither in the environment nor (for this test) in a .env file.
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("src.pipeline.llm.load_env", lambda: None)

    refused = text_of(browser.post("/run/start", data=run_form(**{"embed.method": "openai-small"})))
    assert ("OPENAI_API_KEY is not in the .env file, "
            "so OpenAI text-embedding-3-small cannot be used.") in refused
    assert '<option value="openai-small" selected>' in refused, "the choice is still there"
    with RunStore(files / "results.db") as store:
        assert store.list_runs() == [], "a refused run records nothing"


def test_a_run_that_stops_says_why_and_records_nothing(browser, files, monkeypatch):
    def no_network():
        raise RuntimeError("no network")

    monkeypatch.setenv("OPENAI_API_KEY", "a-key-for-the-test")
    monkeypatch.setattr("src.rag.embeddings.openai_client", no_network)

    page = browser.post("/run/start", data=run_form(**{"embed.method": "openai-small"}))
    assert page.status_code == 200
    assert "The run stopped and nothing was recorded. RuntimeError: no network" in text_of(page)
    with RunStore(files / "results.db") as store:
        assert store.list_runs() == []


def test_the_answerer_and_judge_offer_the_models_of_models_yaml(browser, files, monkeypatch):
    page = text_of(browser.get("/run", params={"project": "fixture"}))
    assert "Grounded answer with citations" in page
    assert "LLM judge (scoring rubric)" in page
    assert '<select id="generate.grounded.model" name="generate.grounded.model">' in page
    assert '<option value="gpt-4o-mini" selected>' in page, "the answerer starts on gpt-4o-mini"
    assert '<select id="judge.rubric.model" name="judge.rubric.model">' in page

    not_listed = run_form(**{"generate.method": "grounded", "generate.grounded.model": "no-such-model"})
    refused = text_of(browser.post("/run/start", data=not_listed))
    assert "Answer generation: model: &#39;no-such-model&#39; is not listed in models.yaml" in refused

    # No key: neither in the environment nor (for this test) in a .env file.
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("src.pipeline.llm.load_env", lambda: None)
    no_key = run_form(**{"judge.method": "rubric", "judge.rubric.model": "gpt-4o"})
    refused = text_of(browser.post("/run/start", data=no_key))
    assert "OPENAI_API_KEY is not in the .env file, so LLM judge (scoring rubric) cannot be used." in refused
    with RunStore(files / "results.db") as store:
        assert store.list_runs() == []


def test_one_question_can_be_opened(browser):
    _, run_id = make_run(browser)
    page = text_of(browser.get("/run", params={"project": "fixture", "run": run_id, "question": "f3"}))
    assert "f3 · What is the meal allowance per day when travelling?" in page
    assert "The meal allowance when travelling is 40 pounds per day." in page
    assert "Proxy score." in page and "1. expenses" in page


def test_a_changed_setting_is_used_and_shown(browser):
    page, run_id = make_run(browser, "strict", **{"generate.fake-extract.abstain_below": "0.6"})
    shown = text_of(page)
    assert ">4 / 5<" in shown and "Not successful: f4" in shown
    assert shown.count("Changed from default") == 1, "only the one setting that was changed"
    assert "Changed from default · Decline below this score: 0.6" in shown, \
        "the form shows the settings that made the result"

    copied = text_of(browser.get("/run", params={"project": "fixture", "copy_from": run_id}))
    assert 'name="generate.fake-extract.abstain_below" value="0.6"' in copied
    defaults = text_of(browser.get("/run", params={"project": "fixture", "copy_from": "defaults",
                                                   "run": run_id}))
    assert 'name="generate.fake-extract.abstain_below" value="0.15"' in defaults
    assert f"strict · {run_id}" in defaults, "the result stays on the page"


def test_settings_that_cannot_be_used_are_refused_and_kept(browser, files):
    bad = run_form("bad", **{"chunk.method": "fixed", "chunk.fixed.size": "100",
                             "chunk.fixed.overlap": "100"})
    page = text_of(browser.post("/run/start", data=bad))
    assert "These settings cannot be used. Chunking: overlap must be smaller than size" in page
    assert 'name="chunk.fixed.overlap" value="100"' in page, "what was typed is still there"
    assert 'value="bad"' in page

    too_small = run_form(**{"chunk.sentence.size": "5"})
    assert "Chunking: size: Input should be greater than or equal to 50" in text_of(
        browser.post("/run/start", data=too_small))
    with RunStore(files / "results.db") as store:
        assert store.list_runs() == [], "a refused run records nothing"

    unknown = browser.post("/run/start", data=run_form(**{"chunk.method": "no-such-method"}))
    assert unknown.status_code == 400


def test_an_unticked_box_is_read_as_off(browser, files):
    form = run_form("across-sections")
    del form["chunk.sentence.respect_sections"]
    page = browser.post("/run/start", data=form)
    with RunStore(files / "results.db") as store:
        record = store.load_run(page.url.params["run"])
    assert record.manifest.config["chunk"]["settings"]["respect_sections"] is False


# ─── Compare and decide ─────────────────────────────────────────────────────

def test_compare_needs_two_runs(browser):
    assert "Two runs are needed" in browser.get("/compare", params={"project": "fixture"}).text
    make_run(browser)
    assert "Two runs are needed" in browser.get("/compare", params={"project": "fixture"}).text


def test_compare_shows_what_changed_and_what_broke(browser):
    _, baseline = make_run(browser, "baseline")
    _, strict = make_run(browser, "strict", **{"generate.fake-extract.abstain_below": "0.6"})

    # With no runs named, A is the run before last and B is the last.
    page = text_of(browser.get("/compare", params={"project": "fixture"}))
    assert f'<option value="{baseline}" selected>' in page and f'<option value="{strict}" selected>' in page
    assert "Both runs used offline stand-ins" in page
    assert "<strong>Changed:</strong> generate.fake-extract: abstain_below 0.15 → 0.6" in page
    assert ">4 / 5<" in page and '<div class="tile-small bad">-20 pts</div>' in page
    assert "0 fixed · 1 broke · 4 unchanged" in page
    assert "<td>5 / 5 (100%)</td> <td>4 / 5 (80%)</td> <td>-20 pts</td> <td> A </td>" in page
    assert '<span class="badge bad">Broke</span>' in page

    other_way = text_of(browser.get("/compare", params={"project": "fixture", "a": strict, "b": baseline}))
    assert "1 fixed · 0 broke" in other_way and '<div class="tile-small good">+20 pts</div>' in other_way

    same = browser.get("/compare", params={"project": "fixture", "a": strict, "b": strict})
    assert "Choose two different runs." in same.text


def test_a_decision_is_recorded_with_its_evidence(browser, files):
    _, baseline = make_run(browser, "baseline")
    _, strict = make_run(browser, "strict", **{"generate.fake-extract.abstain_below": "0.6"})
    decision = {"project": "fixture", "a": baseline, "b": strict, "stage": "generate",
                "question": "Which abstention threshold?", "chosen": baseline,
                "reason": "0.15 keeps f4; 0.6 declines it.", "revisit_when": "With a real embedder."}

    without_reason = text_of(browser.post("/compare/decide", data=dict(decision, reason=" ")))
    assert "A decision needs both the question and the reason." in without_reason
    assert 'value="Which abstention threshold?"' in without_reason, "what was typed is still there"
    assert not (files / "evidence").exists()

    page = text_of(browser.post("/compare/decide", data=decision))
    assert "Decision 1 recorded. Evidence table:" in page
    assert "Decisions recorded (1)" in page and "0.15 keeps f4; 0.6 declines it." in page

    (evidence_file,) = (files / "evidence").glob("*.md")
    evidence = evidence_file.read_text(encoding="utf-8")
    assert evidence_file.name == "decision-001-which-abstention-threshold.md"
    assert baseline in evidence and strict in evidence and "OFFLINE STAND-IN RUNS" in evidence

    with RunStore(files / "results.db") as store:
        (recorded,) = store.list_decisions()
    assert recorded.chosen_run == baseline and recorded.rejected_runs == [strict]

    neither = browser.post("/compare/decide", data=dict(decision, chosen="someone-else"))
    assert neither.status_code == 400
