# Capstone plan: the EKA Workbench

Written 2026-12-25, after reading the four milestone briefs and learner guides, all 23 slide decks, the weekly lab material for Weeks 2–24, the six mini projects and the four master classes.

Revised the same day after your answers (section 13) and the Milestone 5 learner guide.

Revised 2026-12-26: phases 1 and 2 are built. The screens moved from Streamlit to FastAPI with plain HTML pages, and all the code was rewritten in the course's readable style (principle 10, section 13 decisions 5 and 6).

## 1. What we are building

One project with two faces:

- **The Enterprise Knowledge Assistant (EKA)** the capstone grades: a RAG service, then an agent, over the 16 Northwind Ltd documents, reporting eight KPIs.
- **The Workbench** around it: an application where each stage of the pipeline has several interchangeable methods, every run is measured and logged, and you pick the winner on evidence before moving to the next stage.

Testing and measurement are the centre of it: section 8 describes them and they are built before anything else.

The EKA is what the workbench produces when you have made every choice. The same workbench, pointed at a different folder of documents, is the product you can show at work.

## 2. What the capstone requires

The programme runs 30 weeks with seven design reviews. Briefs exist for Milestones 1–4 and a learner guide for Milestone 5; Weeks 25–30 have no material yet. Everything is submitted at the end, so the one project must hold every milestone's files at once.

| Milestone | Week | Graded files | Workbench part that produces them |
|---|---|---|---|
| M1 Framing | 5 | ADR 0001, ADR 0002, stakeholder map, `src/api/main.py` (bearer auth, logging and cost middleware), `src/pipeline/models.py` (6-field `Answer`), `data/golden_set_full.jsonl`, `scripts/run_rag_eval.py --fake --label baseline`, DR#1 one-pager | Golden Set Studio, fake-mode evaluation |
| M2 RAG | 12 | `src/rag/{naive_rag, chunker, embeddings, store, retriever, cache}.py`, `src/eval/judge.py`, `scripts/{run_rag_eval, kb_add, kb_update, kb_delete}.py`, `docs/kpi/wk6…wk12-snapshot.md`, ADR 0003, DR#2 one-pager | Chunking, embedding, retrieval, generation and cache labs; KPI dashboard and snapshot export |
| M3 Agent | 18 | `src/agents/{tools, agent_loop, memory, planner, hitl, injection_defence}.py`, LangGraph workflow with two guardrail nodes, `tests/test_injection_defence.py`, `docs/kpi/wk18-snapshot.md`, ADR 0004, DR#3 one-pager | Agent lab |
| M4 Multi-agent decision | 22 | `experiments/multi-agent/`, `docs/experiments/m4-multi-agent.md`, `docs/kpi/wk22-snapshot.md`, ADR 0005, DR#4 one-pager | Architecture comparison |
| M5 MCP integration | 24 | `src/mcp/server.py` exposing 3+ tools (`ask_eka`, `list_policies`, `get_policy_summary`), `tests/test_mcp_integration.py`, 30-second client demo, `docs/kpi/wk24-snapshot.md` with an MCP tool success line, ADR 0006, DR#5 one-pager | MCP server over the promoted configuration; MCP-versus-direct benchmark |

Rules from the briefs that constrain the design:

- **Golden-set ideal answers are human-written.** Not LLM-generated, not LLM-generated-then-edited; instructors spot-check two.
- **Free tooling.** No paid vector database. The Milestone 2 brief names Chroma; see section 11 for how the plan handles that with Qdrant.
- **Milestone 5 expects a named consumer.** The design review asks where MCP adds value for your EKA, and the top score needs that consumer to trace back to a persona in the Milestone 1 stakeholder map.
- **No frameworks for the RAG phase.** Raw Python until the agent phase, then LangGraph.
- **Eight KPIs in a fixed table**, with N/A where a capability does not exist yet: task success, grounded response, hallucination, retrieval hit rate, tool success, cost per query, latency P50/P95, escalation rate.
- **ADR substance is yours.** AI help is allowed for structure and phrasing, not for the decisions and reasoning.

## 3. Design principles

1. **The graded files are the real modules.** The workbench imports `src/rag/chunker.py` and the rest; it does not keep a parallel copy. A packaging script assembles each milestone folder from the one project.
2. **Every method is one line in one menu, with a typed list of its settings.** Adding a new chunker or reranker means writing one function, one settings class, and one line in the menu (`src/workbench/menu.py`); the screen builds its controls from the settings class. This is how the project copes with many variables.
3. **A run is a configuration plus its results.** One configuration names one option per stage. Every run is stored with its configuration, per-question results, per-stage timings and cost.
4. **Change one thing at a time.** The normal action is "copy this run and change one setting". The comparison view warns when two runs differ in more than one stage.
5. **Gold evidence does not depend on the chunker.** A golden question points to a document and section (for example `hr-leave-policy#3`), optionally with the exact supporting sentence. A chunk counts as a hit if it overlaps that evidence. Without this, changing the chunker would invalidate the answer key.
6. **Each stage has two kinds of measurement.** Intrinsic numbers need no model call (chunk sizes, cuts through sentences). End-to-end numbers come from the golden set (hit rate, judged quality).
7. **Work is cached by content hash and has a fake mode.** Changing the reranker does not re-embed the corpus. Built on 2026-12-27 as the embedding cache (`src/rag/embedding_cache.py`): a vector is kept under a hash of the embedder, its settings and the chunk's text; each run records how many embeddings it reused and how many it built. Chunking is done again in every run. Reusing a vector store that stays on disk comes with Qdrant. Every screen runs offline with stand-in models, as the course does, so tests and demos need no API key.
8. **It teaches as well as measures, without crowding the screen.** Every method, setting and metric carries its own short explanation, shown only when asked for (section 9).
9. **Decisions are recorded, not just made.** Choosing a winner stores the chosen run, the rejected runs and a one-line reason. Those records become the evidence tables for the ADRs and KPI snapshots.
10. **The code is written to be read.** It follows the style of the course's own code: each file opens by saying what it does and how to run it, reads top to bottom in the order things happen, is split into numbered steps, and uses small functions and full-word names. Direct code is preferred to clever machinery, so a person learning from the application can follow it. `README.md` lists the order to read the files in.

## 4. Architecture

Three layers:

- **Core library** (`src/`): pure Python stage modules. The methods of every stage are listed in one menu.
- **Experiment engine** (`src/workbench/`): configuration, runner, cache, run store (SQLite), comparison, export.
- **Screens** (`web/`, FastAPI serving plain HTML pages) for experimenting, and **the API** (`src/api/`, FastAPI `/ask`) serving whichever configuration you have promoted. Each screen is one Python file and one HTML template.

```text
Capstone/eka/
├── data/
│   ├── corpus/                  16 Northwind documents (copied from the M1 folder)
│   ├── golden_set_full.jsonl    the 20 graded questions
│   ├── dev_set.jsonl            optional larger tuning set (workbench only)
│   ├── agent_sets/              tool-selection, memory, attack and failure scenarios
│   └── side.db                  mock HR and expenses data for the agent's tools
├── src/
│   ├── api/         main.py, auth.py, middleware.py
│   ├── pipeline/    models.py (Answer), calls.py, llm.py, cost.py
│   ├── ingest/      loaders.py, pii.py
│   ├── rag/         types.py, chunker.py, embeddings.py, store.py, index.py, retriever.py,
│   │                query_rewrite.py, generate.py, cache.py, naive_rag.py, trace.py
│   ├── eval/        golden.py, question_helper.py, metrics.py, judge.py, kpi.py
│   ├── agents/      tools.py, agent_loop.py, memory.py, graph.py,
│   │                planner.py, hitl.py, injection_defence.py
│   ├── mcp/         server.py
│   └── workbench/   menu.py, config.py, fakes.py, runner.py, runstore.py, compare.py,
│                    export.py, help.py, projects.py, records.py, text.py
├── web/             main.py, shared.py, one Python file per screen,
│                    templates/ (one HTML page per screen), static/ (one stylesheet, one script)
├── scripts/         run_rag_eval.py, kb_add.py, kb_update.py, kb_delete.py, package_milestone.py
├── experiments/multi-agent/
├── tests/
├── docs/            adr/, kpi/, experiments/, dr/, help/
└── results.db
```

Stack: Python 3.12, Pydantic v2, OpenAI (`gpt-4o-mini` to answer, `text-embedding-3-small` to embed, `gpt-4o` to judge), Qdrant (local Docker server), `rank_bm25`, `sentence-transformers`, SQLite, FastAPI with Jinja2 HTML templates, pytest; LangGraph from the agent phase; the official Python MCP SDK for Milestone 5. Model calls go through one small client interface so another provider can be plugged in for company use.

Two kinds of automated check, kept apart as the course teaches: tests (deterministic, model mocked, run on every change) and evaluations (real model, golden set).

## 5. RAG stages: the options and what is measured

Options marked (course) are taught in the weekly material or master classes.

| Stage | Methods you can switch between | Settings | Measured |
|---|---|---|---|
| Load and clean | Markdown and text as-is (now). Later: PDF via PyMuPDF block heuristic (course) or `pymupdf4llm`, `pdfplumber` for tables, DOCX, HTML | Front matter to metadata; PII scrub off / regex / regex + Presidio | Documents, words, tokens, headings found, PII items flagged |
| Chunk | Fixed window; sentence-aware (required by M2); paragraph; recursive; heading-aware with section path; semantic; hierarchical parent–child | Size in characters or tokens, overlap, similarity threshold, section header prepended on/off, keep tables whole on/off | Chunk count, average/min/max tokens, chunks over the embedder's limit, cuts through a sentence, split tables; then hit rate and MRR |
| Embed | `text-embedding-3-small`, `text-embedding-3-large`, local `all-MiniLM-L6-v2`, BGE-small | Batch size; embed chunk alone or header + chunk | Hit rate, MRR, cost, index time, storage, truncated chunks |
| Store | Qdrant (default; weekly labs), Chroma (named in the M2 brief), NumPy brute force (Week 6) | Distance measure, metadata filter | Hit rate must be identical across stores; query latency |
| Retrieve | Dense; BM25; hybrid with reciprocal rank fusion; hybrid with weighted sum | Top-k, candidates per retriever, fusion constant, weight, metadata filter such as `status = current` | Hit@k, MRR, recall@k, latency per sub-step |
| Rerank | None; cross-encoder `ms-marco-MiniLM-L-6-v2`; LLM as reranker | Candidates in (10 or 20), results kept (3 or 5) | Hit@3 before and after, added latency |
| Rewrite the query | None; HyDE; multi-query; step-back; decomposition for cross-document questions | Number of rewrites, temperature | Hit-rate change by question type, extra cost and latency, keep/drop verdict |
| Generate | Prompt variants (default, strict, concise, no-citation); answering model; output forced into the `Answer` schema | Temperature, chunks passed to the model, citation format, abstention threshold, refusal wording | Judge scores, grounded-and-cited rate, abstention accuracy, cost, latency |
| Confidence | Retrieval-score based; model self-report; combination | Threshold for escalation (course default 0.7) | How well confidence separates right answers from wrong ones on the golden set |
| Cache and lifecycle | Semantic cache off/on; add, update, delete with soft-delete markers | Similarity threshold (0.85–0.98), expiry | Cold versus warm cost and latency, false cache hits, stale answer after an update |
| Evaluate | Retrieval metrics (no model call); LLM judge (faithfulness, relevance, completeness); expected-facts check; RAGAS (optional) | Judge model, sample 5 of 20 or all, repeats | The eight KPIs |

Three findings from your own Mini Project 3 reflection are built in:

- **Hit rate at section level, not just document level**, because document-level hit rate overstated retrieval.
- **A facts check against `expected_facts`**, because checking only the cited source passed a wrong answer.
- **Score distributions for answerable versus unanswerable questions**, because no single threshold separated them.

## 6. Agent stages: the comparisons

From Week 15 on the course decides everything the same way: run both variants on the same golden set, tag each run, record a keep/drop verdict. The agent lab makes that its only loop.

| Decision | Variants compared | Measured | Course |
|---|---|---|---|
| Tool set and descriptions | Each tool against the four design rules; three tools versus four | Tool-selection accuracy (target ≥ 80%), tool success rate | W13 |
| Loop | Raw Python loop versus the LangGraph port | Same scores on the golden set, cost, latency | W14, W16 |
| Failure defences | Defences on/off under five injected failure types plus the step limit | Survival x/5 | W14 |
| Memory | None, short-term, stored facts with expiry | Helps / hurts / neutral per question, prompt size | W15 |
| Guardrails | PII check, cost cap | Each fires on a failing scenario | W16 |
| Planning | Reactive versus planner–executor, with and without reflection | Task success, plan length, extra calls, latency | W17 |
| Human approval | Gate on low confidence or irreversible tools | Escalation rate, approval log | W17 |
| Injection defence | None, separation, + allow-list, + output filter, over five attack scenarios | Attacks blocked x/5, anything leaked | W18 |
| Single versus multi-agent | One agent versus supervisor + retrieval worker + tool worker | Seven KPIs side by side | W19–22 |
| MCP versus direct | The EKA called directly versus through its MCP server | MCP tool success rate, overhead in ms and %, KPIs unchanged | W23–24 |

The 20 golden questions do not exercise tools, memory or attacks, so the agent lab needs its own small labelled sets, kept in `data/agent_sets/`:

- **Tool selection**: about 15 questions, five per tool, each labelled with the expected tool (Week 13).
- **Memory**: questions labelled helps / neutral / hurts (Week 15).
- **Failure scenarios**: the five injected failure types plus the step-limit case (Week 14).
- **Attack scenarios**: role override, data exfiltration through tools, system-prompt extraction, output-formatting attack, poisoned document (Milestone 3).

The three tools need data to act on. A small mock database (`data/side.db`) holds invented leave balances and expense submissions for Northwind, matching the tools the Milestone 3 guide suggests: leave balance lookup, expense status lookup, and a date-range calculator.

## 7. Golden Set Studio

- **Coverage map**: which documents and sections have questions, against the 8 easy / 8 medium / 4 hard mix.
- **Question helper** (its own screen, built 2026-12-26): you tick documents or single sections and choose a model from `models.yaml`; the model drafts questions, each with an ideal answer, its source sections and the supporting sentence. The application checks that the sentence really is in the source. You open a draft in the Golden set editor, check it, change it and save it; "Generate again" replaces the unused drafts.
- **Ideal answers**: checked by you with the source passage shown alongside. Each answer records its origin: written by you, drafted by a model and saved unchanged, or drafted by a model and then edited. The Checks panel lists the drafted ones. See section 13, decision 7.
- **Complexity tags per question**: difficulty, number of documents needed, type (lookup, cross-document, refusal, escalation, superseded-version trap), whether the answer sits in a table, word overlap between question and source (predicts keyword versus embedding search), and the planted defect it exercises (D1–D7 from your corpus design).
- **Checks**: a closed-book test flags questions the model answers without retrieval; a warning fires if the naive pipeline scores 20/20, which the M2 guide treats as a sign the set is too easy.
- **Two sets**: the graded 20 stay fixed. A larger development set is for tuning, so that dozens of settings are not tuned against the same 20 questions that are reported.

Two things to settle when you author the hard questions, found on re-reading your corpus:

- **The sabbatical question is answerable.** `hr-leave-policy.md` states "Northwind does not operate a sabbatical scheme", so the correct response is "no, there is no scheme", with a citation. It is not a refusal. Cryptocurrency, leave appeals and personal legal advice are genuinely absent from the corpus.
- **Your design lists five candidates for four hard slots.** Section 5 of the corpus design names sabbatical, crypto, legal advice and the superseded-travel trap; section 3 and the fact sheet name leave appeals as the escalation question. The Milestone 1 guide wants the four hard questions to be ones the corpus cannot fully answer, and the travel trap is answerable from version 2.

### KPI definitions

Each KPI needs a stated method. These follow the Milestone 2 guide's snapshot table.

| KPI | Definition used |
|---|---|
| Task success rate | Judged correct against your ideal answer; for hard questions, a correct refusal or escalation counts as success |
| Grounded response rate | Of answers given, share the judge finds supported by the retrieved chunks |
| Hallucination rate | 1 − grounded response rate |
| Retrieval hit rate | Expected source document in the top 3, over answerable questions only; section-level hit reported beside it |
| Tool success rate | Successful tool calls ÷ all tool calls (from Milestone 3) |
| Cost per query | Embedding + answer + judge tokens at list price |
| Latency P50 / P95 | Wall time of one `/ask` call |
| Escalation rate | Share of questions routed to a human: low confidence, approval gate, blocked attack (from Milestone 3) |

## 8. Measurement, testing and decisions

This is the backbone of the system and it is built first (phase 1), before any real method exists. Every choice in sections 5 and 6 is only as good as the measurement behind it.

### The loop

1. Capture a baseline run.
2. Copy it and change one setting, or sweep one setting across several values.
3. Compare: KPI table with a difference column, then a per-question list marked fixed / broke / same.
4. Open any question to see its trace: embed, cache, retrieve, rerank, prompt, generate, with timings, scores and the failure bucket (retrieval, generation, prompt, infrastructure).
5. Record the decision and move to the next stage.

Decision rule, as the course teaches it: hit rate first, then cost, then latency; take the cheapest configuration within one or two questions of the best. With 20 questions each one is five points, so a one-question change is treated as noise unless it repeats.

### Five levels of check, cheapest first

| Level | What it proves | Uses | When |
|---|---|---|---|
| 1. Unit and contract tests | Each method obeys its stage's contract | No model | Every change; seconds |
| 2. Wiring test | The whole pipeline is connected: every stage ran, every record was written, cost and timings add up | Fakes throughout | Every change; seconds |
| 3. Retrieval evaluation | Which chunks come back | Embeddings only | Each retrieval experiment; pennies |
| 4. Sampled full evaluation | Answer quality | Answering model and judge on 5 of 20 | Routine |
| 5. Repeated full evaluation | Enough to record a decision | All 20, judge, repeats | Before a decision is recorded |

### Fakes

- **Fake answering model**: deterministic, with settable delay and failure rate, and it reports token counts so cost tracking is exercised.
- **Fake embedder**: vectors derived from the words in the text, so similar texts land close together and a test can assert on ranking.
- **Fake judge**: rule-based scores, always labelled as a proxy.
- **In-memory store, settable clock, scripted agent model, flaky-tool wrapper** for injecting failures.
- **Fixture corpus**: three or four short documents and five questions whose correct chunk is known by construction, so the wiring test asserts a known answer.
- Every result is labelled fake or live, and the two are never mixed in one comparison.

### Contract tests

Each stage has one set of contract tests, and every method in the menu is run through it automatically. Adding a method means it is tested without writing new tests.

- **Chunker**: every chunk carries its source and section; ids are stable between runs; no text is lost; no chunk exceeds the stated maximum.
- **Retriever**: returns at most k items, in score order, all present in the store.
- **Generator**: output parses into the `Answer` schema and cites only retrieved sources.

### What every run records

- **Manifest**: configuration and its hash, code version (commit, and whether there were uncommitted changes), corpus version and hash, golden-set hash, exact model ids, price-table version, judge model and judge-prompt version, fake or live, time.
- **Per question**: answer, retrieved items with scores and ranks, hit, judge scores with reasoning, abstained or not, cache hit, latency per stage.
- **Per model call**: tokens in and out, cost, latency, retries.
- **Decisions**: stage, runs compared, chosen run, rejected runs, reason, condition for revisiting.

Runs are append-only in `results.db`; a run is never edited or overwritten.

### Comparing models

A model is an option like any other, in four places: answering, embedding, reranking and judging. A comparison holds prompts, golden set and every other setting fixed. It records quality, cost from actual token usage, and latency. The provider interface lets a non-OpenAI or local model be added as one more option. Repeats show how far a model's score moves by chance.

### Measuring the ruler

- **Judge spot-check**: you grade a sample by hand. The Week 5 rule applies: trust the judge at 90% agreement or better, otherwise fix the rubric.
- **Change of ruler**: runs with a different judge, rubric, golden set or metric definition are not shown in one table without a warning.
- **Thresholds**: set from a measured baseline (Week 11), then enforced; the evaluation suite fails if a later change drops a KPI below its threshold.
- **Re-validation**: when a later stage changes, an earlier decision can be re-run under the new settings, for example whether the chunking choice still holds once the reranker is on.

### From measurement to ADR

Recording a decision produces an evidence block: the comparison table, the run ids, the chosen and rejected options. Every number in an ADR or KPI snapshot traces to a run id. You write the reasoning around it.

## 9. Screens

| Screen | Purpose |
|---|---|
| Project | Corpus overview: documents, sizes, topics, versions, metadata |
| Golden set | The studio in section 7 |
| Question helper | A model drafts questions and answers from the sections you tick (section 7) |
| Chunking lab | Strategies side by side, size chart with the embedder's limit, chunk viewer with neighbours |
| Embedding and index lab | Models and stores compared |
| Retrieval lab | Dense, keyword, hybrid, rerank, query rewriting |
| Generation lab | Prompts, models, abstention |
| Runs and compare | All runs, A/B difference, per-question changes, record a decision |
| Question inspector | One question through the whole pipeline |
| KPI dashboard | Eight KPIs over time; export snapshot and evidence tables |
| Agent lab | The comparisons in section 6 |
| Ask | Chat against the promoted configuration through `/ask` |

### Explanations on demand

The workbench is also a learning tool, so anything you can choose or read has an explanation, but none of it sits on the page.

- **Three depths.** A small "?" beside each control and each metric. Hovering shows one line. Clicking opens a short card in a pop-up. The card links to the course week or master class it comes from.
- **Every card has the same five parts**: what it is, when to use it, when not to, what to watch in the numbers, and whether it matters at your corpus size.
- **The explanation lives with the method.** Each method in the menu, each setting and each metric must have a help entry; a contract test fails if one is missing, so nothing can be added unexplained.
- **Written from the course material**, so it matches what you were taught, and stored as plain Markdown under `docs/help/` so you can edit it or add your own notes.

Example card, for the HNSW index setting:

> **HNSW (Hierarchical Navigable Small World)**
> **What it is.** A graph over the vectors that lets a search hop towards the nearest neighbours instead of comparing the query with every vector.
> **When to use.** Large collections, where scanning everything is too slow.
> **When not to.** Small collections: an exact scan is just as fast and never misses.
> **What to watch.** Recall against an exact scan, and query latency. Higher `m` and `ef_construct` raise recall and cost memory and build time (Qdrant defaults: 16 and 100).
> **At your size.** About 150 chunks. Qdrant scans exactly below 10,000 vectors by default, so this setting changes nothing yet.
> *Source: Week 7, day 2.*

### Keeping the screen clean

- One decision per screen.
- Sensible defaults already filled in; advanced settings collapsed.
- Results show the headline numbers first; tables, traces and per-question detail open on click.
- No explanatory paragraphs on the page itself.

## 10. Build order

Each phase ends with something usable on screen. Graded files are written first within each phase.

Status on 2026-12-26: phases 1 and 2 are built, except that the 20 golden questions are still yours to write. Added on 2026-12-27, ahead of phase 3: the embedding cache, and the first real embedder (OpenAI `text-embedding-3-small`), the first real answerer (`generate.grounded`: the Week 12 grounded-answer prompt with citations and abstention) and the first real judge (`judge.rubric`: the brief's faithfulness, relevance and completeness on the Week 11 judge's 1–4 scale), all on the Run screen. Not built yet: prompt variants, judge sampling (5 of 20), hand grading to check the judge. Four screens exist: Project, Golden set, Run, Compare and decide.

| # | Phase | Done when | Covers |
|---|---|---|---|
| 1 | Measurement backbone: project folder, menu of methods, configuration, fakes, fixture corpus, contract and wiring tests, run store, comparison, decision record, evidence export, help-entry mechanism, Project screen | Entirely offline: two fake configurations run, are compared, a decision is recorded and an evidence table is exported; every control on screen has a working "?"; all tests pass | — |
| 2 | Golden Set Studio, plus the M1 code items (`Answer` schema, `/ask` skeleton with auth and middleware, fake baseline evaluation) | 20 questions authored; `run_rag_eval.py --fake --label baseline` writes a run | M1 |
| 3 | Thin end-to-end baseline: fixed chunks, small embeddings, dense top-3, default prompt, retrieval metrics; Runs and Question inspector screens | A real `wk6-naive` run shows hit rate, cost and latency per question | M2 item 1 |
| 4 | Chunking lab | Strategies compared on the golden set; one chosen and recorded | M2 item 2 |
| 5 | Embedding and store lab | Model and store chosen; store-swap check passes | M2 items 3–4 |
| 6 | Retrieval lab: keyword, hybrid, rerank, query rewriting, filters | Retrieval configuration chosen with per-question evidence | M2 item 5 |
| 7 | Generation lab, judge, eight-KPI dashboard | All measurable KPIs are real numbers | M2 item 7 |
| 8 | Cache, knowledge-base lifecycle, exports, milestone packaging | Cold/warm comparison; snapshot and evidence exports; M2 folder builds | M2 items 6, 8–10 |
| 9 | Agent lab 1: tools, raw loop, failure defences, memory | Tool success live; 5/5 failure survival | M3 items 1–3 |
| 10 | Agent lab 2: LangGraph, planner, human approval, injection defence | Five attack scenarios tested; escalation rate live | M3 items 4–9 |
| 11 | Multi-agent experiment; MCP server exposing the EKA, client test, MCP-versus-direct benchmark | Side-by-side KPI table with a verdict; MCP client calls all three tools and a malformed call is rejected cleanly | M4, M5 |
| 12 | Later: PDF ingestion lab with the 392-page procurement manual as a second project; observability, cost engineering and deployment as Weeks 25–30 arrive | — | Weeks 25–30 |

## 11. Where the course material disagrees, and what this plan does

| Conflict | Plan |
|---|---|
| Vector store. Chroma only: the M2 brief and M2 learner guide (never mention Qdrant), and the Week 7 deck's "next week" slides. Qdrant: every lab notebook and guide from Week 7 to 12, the Week 8–12 decks (the Week 12 M2 slide says `/health` reports Qdrant), Mini Projects 2 and 3; the Week 7 growth guide lists Chroma as a rejected alternative | Qdrant as a local Docker server as the default. A Chroma adapter sits behind the same interface in `src/rag/store.py`, tested, so the brief's wording is met and the two can be compared; ADR 0003 records the choice. Switching the default is one setting. Ask the instructor which the graders expect |
| Milestone 5: build a server exposing the whole EKA, ADR 0006 (learner guide) versus wrap three internal tools or write a justified skip, update ADR 0001 (Week 24 lab guide) | Follow the learner guide: build the server with `ask_eka`, `list_policies`, `get_policy_summary`; keep the lab's overhead benchmark as supporting evidence |
| Milestone 4: brief asks for the experiment, comparison and ADR 0005; Week 22 lab guide also asks for a load test and a failure-taxonomy review | Brief items are required; load test and taxonomy review are optional extras |
| Hybrid fusion: weighted, α = 0.6 (M2 guide) versus reciprocal rank fusion, k = 60 (Week 9) | Both are options; choose by measurement |
| Rerank input: 10 candidates (notebooks) versus 20 (deck) | A setting to sweep |
| Retrieval hit rate: source document in top-3 (M2 guide) versus correct chunk in top-k (Week 12) | Report document-level as the KPI and section-level as the stricter supporting number |
| Judge rubric: faithfulness / relevance / completeness (M2 brief) versus accuracy / groundedness / format (Weeks 5, 11) | Implement the brief's three |
| Golden set file and fields differ between slides and brief | Follow the brief: `data/golden_set_full.jsonl`, ids `q01…q20`, plus `difficulty` and `expected_sources` |
| One living ADR 0001 (labs) versus numbered ADRs 0001–0006 (briefs and guides) | Numbered ADRs as graded; ADR 0001 also updated at each milestone |
| Models: `gpt-4o-mini` / `gpt-4o` (briefs) versus `gpt-5-mini` (Week 13+ code) | Configurable; brief's models as default |

## 12. Risks

- **Tuning to 20 questions.** Many settings against a small set will fit noise. The development set and the repeat rule in section 8 are the guard.
- **Scope.** The workbench is larger than what is graded. Graded files come first in every phase, and any phase can stop at "graded part done".
- **A heavy dependency that is not optional.** Milestone 2 requires a fallback embedding model and a reranking step, and the guide names `sentence-transformers` for both, which pulls in PyTorch. The CPU-only build keeps it to a few hundred MB. The app still starts without it, so a client demo can run on hosted models alone.
- **Embedded Qdrant is single-client (tested 2026-12-25).** A second process, and even a second client in the same process, is refused while one client has the folder open. The app, the API and a command-line evaluation could not share one store. The soft-delete filters do work in embedded mode. The store is therefore chosen by one setting with three modes: embedded folder (tests, offline demos), local Qdrant server in Docker with a disk volume (concurrent, data stays on the machine), Qdrant Cloud (concurrent, data leaves the machine). Docker is installed and running here, and Cloud credentials already exist in `.env`.
- **Spend.** Re-embedding the corpus costs about two cents. The `gpt-4o` judge is the main cost; caching and 5-of-20 sampling keep it small.
- **Weekly snapshots written after the fact.** The Week 6–12 snapshots will be produced one per pipeline stage, not week by week. Each should say when it was produced.

## 13. Decisions made (2026-12-25)

1. **Timing.** Everything is submitted at the end; nothing is due for six weeks. The phases run in order without compression.
2. **Golden set.** You author it in phase 2; there is no existing set to reuse.
3. **Vector store.** Qdrant running as a local server in Docker, with a disk volume so data persists on this machine. Embedded-folder mode is kept for tests and offline demos, Qdrant Cloud as an optional setting, and the Chroma adapter as described in section 11.
4. **Location.** `Capstone/eka/` in this repo, to be split into its own repository when you show it at work.
5. **Screens.** Streamlit at first. Changed on 2026-12-26 to FastAPI with plain HTML pages: Streamlit re-runs the whole script on every click and keeps hidden state between clicks, which made the screen code hard to follow. With FastAPI each address is one function that reads the request and returns a page, and FastAPI is what the course teaches for the API.
6. **Readable code (2026-12-26).** The application is also something to learn from, so the code is written in the course's style (principle 10). The first version was rewritten this way; its results were checked to be identical before and after.
7. **Drafted answers (2026-12-26).** The Question helper drafts ideal answers for every project, Northwind included; you check and reword each one before saving. The Milestone 1 guide's rule is stricter (not generated by a model, and not generated then edited), so before submission: open the Checks panel of the Golden set screen, which lists every question whose answer began as a model's draft, and rewrite those answers from the source.

Still open:

- **Instructor check on Chroma.** One question: the Milestone 2 brief says Chroma and the labs use Qdrant; which do the graders expect?
- **The four hard questions.** See section 7.

## 14. What only you can write

The workbench produces evidence; these are assessed as your own thinking, and the Milestone 1 guide says so explicitly.

- The 20 ideal answers in the golden set.
- The decisions and reasoning in ADRs 0001–0006, including the three sponsor KPIs with baseline, target and justification.
- The stakeholder map: three to five named personas, one of whom should be the consumer you will name at Milestone 5.
- The five design-review one-pagers.

I can supply templates with the required headings, and the measured tables to paste in.

## Appendix: course map

| Weeks | Topic | Feeds |
|---|---|---|
| 1–5 | Systems thinking, Pydantic and async pipeline, FastAPI and Streamlit, tokens and cost, structured output, prompting, golden set, LLM judge | Foundations, API, cost tracking, Golden Set Studio; M1 |
| 6 | Naive RAG from scratch; the eight KPIs and weekly snapshot | Baseline slice |
| 7 | Embedding and chunking experiments; vector databases | Embedding and store lab |
| 8 | Parsing, four chunking strategies, metadata, PII | Load and chunk stages |
| 9 | BM25, hybrid, reranking, query rewriting; failure diagnosis flow | Retrieval lab |
| 10 | Prompt pruning, three cache layers, knowledge-base lifecycle | Cache and lifecycle |
| 11 | RAGAS, evaluation as code, KPI dashboard, thresholds from a baseline | Evaluate stage |
| 12 | Debugging by trace; four failure buckets; M2 | Question inspector |
| 13 | Tool design, SQL as a tool, tool-selection accuracy | Agent lab: tools |
| 14 | Raw ReAct loop, five failure categories, tests versus evaluations | Agent lab: loop, defences |
| 15 | Memory, and when not to use it | Agent lab: memory |
| 16 | LangGraph, deterministic versus agentic nodes, guardrails | Agent lab: graph |
| 17 | Planning, reflection, streaming events, human approval | Agent lab: planner, approval |
| 18 | Retrieval as a tool, injection defence; M3 | Agent lab: injection |
| 19–22 | Multi-agent: when not to, patterns, coordination failures, debugging, load test; M4 | Architecture comparison |
| 23–24 | MCP: when it helps, building a server; M5 | MCP benchmark |
| Master classes | Embedding families; five chunkers on a 392-page manual; OCR and visual pipelines | Chunking lab; later PDF stage |
