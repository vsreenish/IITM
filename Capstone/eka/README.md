# Enterprise Knowledge Assistant (EKA) workbench

An application for building a RAG system, and later an agent, over a set of
company documents. At each stage of the pipeline you can try different methods,
measure each one against a golden set (questions whose correct answers are
already known), record the runs, and record which method you chose and why.

The plan is in [../PLAN.md](../PLAN.md).

## Use

Run every command from this folder (`Capstone/eka`). Python looks for the code
in the folder you are standing in, so from anywhere else it reports
`No module named 'web'`.

```
python -m pytest                                              # all checks; offline, a few seconds
uvicorn web.main:app --reload --port 8010                     # the screens: http://localhost:8010
python scripts/run_rag_eval.py --fake --label baseline        # the Milestone 1 baseline run
python scripts/run_rag_eval.py --fake --label try --project fixture
python -m src.rag.chunker data/corpus/hr-leave-policy.md      # see the chunks of one document
```

`--fake` uses rule-based stand-ins for the embedding model, the answering model
and the judge. It needs no API key and costs nothing. Its numbers prove that the
pipeline is wired up correctly; they say nothing about answer quality.

The API (set a token first; without one it refuses every request):

```
$env:EKA_API_TOKEN = "choose-a-token"                         # PowerShell
uvicorn src.api.main:app --port 8000
curl -X POST http://localhost:8000/ask -H "Authorization: Bearer choose-a-token" -H "Content-Type: application/json" -d '{"question": "How many days of annual leave do I get?"}'
```

A paid model is called in two places, and only when you choose one. Each needs
its API key in the `.env` file at the top of the repository.

On the Run screen, three stages have a real method beside their stand-in:

| Stage | Real method | Model |
|---|---|---|
| Embedding | OpenAI text-embedding-3-small | `text-embedding-3-small` |
| Answer generation | Grounded answer with citations | a chat model from `models.yaml` (starts on `gpt-4o-mini`) |
| Judge | LLM judge (scoring rubric) | a chat model from `models.yaml` (starts on `gpt-4o`) |

A chunk is embedded once: its embedding is kept in the embedding cache and used
again by later runs. From the command line, the same run is
`python scripts/run_rag_eval.py --label first-real --project fixture` (no `--fake`).

The other place is "Generate" on the Question helper screen, when a model other
than the stand-in is chosen. The screen shows roughly what a request will cost
before you send it.

## Reading the code

The code is written to be read. Every file starts by saying what it is for and
how to run or use it, then goes top to bottom in the order things happen, with a
banner comment (`# ─── Step 1: ... ───`) at each part.

To follow one question through the pipeline, read in this order:

| Step | File | What it does |
|---|---|---|
| | `src/rag/types.py` | The data shapes passed from step to step |
| 1 | `src/ingest/loaders.py` | Read the corpus folder into documents |
| 2 | `src/rag/chunker.py` | Cut each document into chunks |
| 3 | `src/rag/embeddings.py` | Turn text into vectors |
| 4 | `src/rag/store.py` | Keep the vectors and find the closest |
| | `src/rag/index.py` | Steps 2 to 4 together: build the index |
| | `src/rag/embedding_cache.py` | Keeps every embedding made, so a chunk is embedded once |
| 5 | `src/rag/retriever.py` | Find the chunks for a question |
| 6 | `src/rag/generate.py` | Write the answer |
| | `src/eval/judge.py` | Mark the answer (used by a run, not by the API) |
| | `src/rag/naive_rag.py` | Steps 5 and 6 together: answer one question |

To follow one run (all the golden questions through one configuration):

| File | What it does |
|---|---|
| `src/workbench/menu.py` | Every stage and the methods it can use, one line each |
| `src/workbench/config.py` | A configuration: one method and its settings for each stage |
| `src/workbench/fakes.py` | The offline stand-ins for the three stages that call a model |
| `src/workbench/runner.py` | Make one run and record everything |
| `src/eval/golden.py` | The golden set: its format, saving, and the checks that guard it |
| `src/eval/metrics.py`, `src/eval/kpi.py` | Retrieval measurements; the eight KPIs |
| `src/workbench/runstore.py` | Where runs and decisions are kept (`results.db`) |
| `src/workbench/compare.py`, `export.py` | Two runs side by side; the evidence table for a decision |

To follow one button press on a screen, start at `web/main.py`. Each screen is
one Python file and one HTML template with the same name:

| Screen | Python | Template |
|---|---|---|
| Project | `web/project_page.py` | `web/templates/project.html` |
| Golden set | `web/golden_page.py` | `web/templates/golden.html` |
| Question helper | `web/helper_page.py` | `web/templates/helper.html` |
| Run | `web/run_page.py` | `web/templates/run.html` |
| Compare and decide | `web/compare_page.py` | `web/templates/compare.html` |

## Layout

| Folder | Contents |
|---|---|
| `data/corpus/` | The 16 Northwind Ltd documents |
| `data/golden_set_full.jsonl` | The 20 graded questions, written on the Golden set screen |
| `src/api/` | The `/ask` service: bearer-token auth, request log, cost tracking |
| `src/ingest/` | Reading documents; the Milestone 1 corpus checks |
| `src/rag/` | The pipeline stages, and the pipeline class that both the evaluation and the API use |
| `src/eval/` | Golden-set format and checks; the question helper that drafts questions and answers; retrieval measurements; the eight KPIs |
| `src/workbench/` | The method menu, configuration, runner, run store, comparison, evidence export, help loader, offline stand-ins |
| `src/pipeline/` | API data shapes, the price table, the model client, the model-call recorder |
| `web/` | The screens: FastAPI pages, HTML templates, one stylesheet, one small script |
| `docs/help/` | The text behind every "?" on screen, as editable Markdown |
| `docs/evidence/` | Evidence tables exported when a decision is recorded |
| `tests/` | Contract tests for every method on the menu; wiring, run-store, golden-set, API, help and screen tests |

## Adding a method

1. Write its function and its settings class in the stage's own file (for a chunker, `src/rag/chunker.py`).
2. Add one line to `ALL_METHODS` in `src/workbench/menu.py`.
3. Add its entries to the matching file in `docs/help/`: one for the method, one for each setting.

The Run screen then offers it, and the contract tests check it, with no further
work. A test fails until the help entries exist.
