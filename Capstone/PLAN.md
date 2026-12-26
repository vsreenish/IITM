# Capstone plan: the EKA Workbench

Written 2026-12-25, after reading the four milestone briefs and learner guides, all 23 slide decks, the weekly lab material for Weeks 2–24, the six mini projects and the four master classes.

## 1. What we are building

One project with two faces:

- **The Enterprise Knowledge Assistant (EKA)** the capstone grades: a RAG service, then an agent, over the 16 Northwind Ltd documents, reporting eight KPIs.
- **The Workbench** around it: an application where each stage of the pipeline has several interchangeable methods, every run is measured and logged, and you pick the winner on evidence before moving to the next stage.

The EKA is what the workbench produces when you have made every choice. The same workbench, pointed at a different folder of documents, is the product you can show at work.

## 2. What the capstone requires

The programme runs 30 weeks with seven design reviews. Briefs exist for Milestones 1–4; Milestone 5 is described only in the Week 24 lab guide; Weeks 25–30 have no material yet.

| Milestone | Week | Graded files | Workbench part that produces them |
|---|---|---|---|
| M1 Framing | 5 | ADR 0001, ADR 0002, stakeholder map, `src/api/main.py` (bearer auth, logging and cost middleware), `src/pipeline/models.py` (6-field `Answer`), `data/golden_set_full.jsonl`, `scripts/run_rag_eval.py --fake --label baseline`, DR#1 one-pager | Golden Set Studio, fake-mode evaluation |
| M2 RAG | 12 | `src/rag/{naive_rag, chunker, embeddings, store, retriever, cache}.py`, `src/eval/judge.py`, `scripts/{run_rag_eval, kb_add, kb_update, kb_delete}.py`, `docs/kpi/wk6…wk12-snapshot.md`, ADR 0003, DR#2 one-pager | Chunking, embedding, retrieval, generation and cache labs; KPI dashboard and snapshot export |
| M3 Agent | 18 | `src/agents/{tools, agent_loop, memory, planner, hitl, injection_defence}.py`, LangGraph workflow with two guardrail nodes, `tests/test_injection_defence.py`, `docs/kpi/wk18-snapshot.md`, ADR 0004, DR#3 one-pager | Agent lab |
| M4 Multi-agent decision | 22 | `experiments/multi-agent/`, `docs/experiments/m4-multi-agent.md`, `docs/kpi/wk22-snapshot.md`, ADR 0005, DR#4 one-pager | Architecture comparison |
| M5 MCP decision | 24 | MCP server or justified skip, trade-off note, `docs/kpi/wk24-snapshot.md`, DR#5 summary | MCP-versus-direct benchmark |

Rules from the briefs that constrain the design:

- **Golden-set ideal answers are human-written.** Not LLM-generated, not LLM-generated-then-edited; instructors spot-check two.
- **Free, in-process tooling.** No paid vector database; the brief names Chroma.
- **No frameworks for the RAG phase.** Raw Python until the agent phase, then LangGraph.
- **Eight KPIs in a fixed table**, with N/A where a capability does not exist yet: task success, grounded response, hallucination, retrieval hit rate, tool success, cost per query, latency P50/P95, escalation rate.
- **ADR substance is yours.** AI help is allowed for structure and phrasing, not for the decisions and reasoning.

## 3. Design principles

1. **The graded files are the real modules.** The workbench imports `src/rag/chunker.py` and the rest; it does not keep a parallel copy. A packaging script assembles each milestone folder from the one project.
2. **Every method is a registered option with a typed parameter schema.** Adding a new chunker or reranker means writing one function and one parameter model; the screen builds its controls from the schema. This is how the project copes with many variables.
3. **A run is a configuration plus its results.** One configuration names one option per stage. Every run is stored with its configuration, per-question results, per-stage timings and cost.
4. **Change one thing at a time.** The normal action is "copy this run and change one setting". The comparison view warns when two runs differ in more than one stage.
5. **Gold evidence does not depend on the chunker.** A golden question points to a document and section (for example `hr-leave-policy#3`), optionally with the exact supporting sentence. A chunk counts as a hit if it overlaps that evidence. Without this, changing the chunker would invalidate the answer key.
6. **Each stage has two kinds of measurement.** Intrinsic numbers need no model call (chunk sizes, cuts through sentences). End-to-end numbers come from the golden set (hit rate, judged quality).
7. **Work is cached by content hash and has a fake mode.** Changing the reranker does not re-embed the corpus. Every screen runs offline with stand-in models, as the course does, so tests and demos need no API key.
8. **Decisions are recorded, not just made.** Choosing a winner stores the chosen run, the rejected runs and a one-line reason. Those records become the evidence tables for the ADRs and KPI snapshots.

## 4. Architecture

Three layers:

- **Core library** (`src/`): pure Python stage modules, each with a registry of methods.
- **Experiment engine** (`src/workbench/`): configuration, runner, cache, run store (SQLite), comparison, export.
- **Screens** (`ui/`, Streamlit) for experimenting, and **the API** (`src/api/`, FastAPI `/ask`) serving whichever configuration you have promoted.

```text
Capstone/eka/
├── data/
│   ├── corpus/                  16 Northwind documents (copied from the M1 folder)
│   ├── golden_set_full.jsonl    the 20 graded questions
│   └── dev_set.jsonl            optional larger tuning set (workbench only)
├── src/
│   ├── api/         main.py, auth.py, middleware.py
│   ├── pipeline/    models.py (Answer), settings.py, cost.py
│   ├── ingest/      loaders.py, pii.py
│   ├── rag/         chunker.py, embeddings.py, store.py, retriever.py,
│   │                query_rewrite.py, generate.py, cache.py, naive_rag.py, trace.py
│   ├── eval/        golden.py, metrics.py, judge.py, kpi.py
│   ├── agents/      tools.py, agent_loop.py, memory.py, graph.py,
│   │                planner.py, hitl.py, injection_defence.py
│   └── workbench/   registry.py, config.py, runner.py, runstore.py, compare.py, export.py
├── ui/              app.py and one page per screen
├── scripts/         run_rag_eval.py, kb_add.py, kb_update.py, kb_delete.py, package_milestone.py
├── experiments/multi-agent/
├── tests/
├── docs/            adr/, kpi/, experiments/, dr/
└── results.db
```

Stack: Python 3.12, Pydantic v2, OpenAI (`gpt-4o-mini` to answer, `text-embedding-3-small` to embed, `gpt-4o` to judge), Chroma, `rank_bm25`, SQLite, Streamlit, FastAPI, pytest; LangGraph from the agent phase. Model calls go through one small client interface so another provider can be plugged in for company use.

## 5. RAG stages: the options and what is measured

Options marked (course) are taught in the weekly material or master classes.

| Stage | Methods you can switch between | Settings | Measured |
|---|---|---|---|
| Load and clean | Markdown and text as-is (now). Later: PDF via PyMuPDF block heuristic (course) or `pymupdf4llm`, `pdfplumber` for tables, DOCX, HTML | Front matter to metadata; PII scrub off / regex / regex + Presidio | Documents, words, tokens, headings found, PII items flagged |
| Chunk | Fixed window; sentence-aware (required by M2); paragraph; recursive; heading-aware with section path; semantic; hierarchical parent–child | Size in characters or tokens, overlap, similarity threshold, section header prepended on/off, keep tables whole on/off | Chunk count, average/min/max tokens, chunks over the embedder's limit, cuts through a sentence, split tables; then hit rate and MRR |
| Embed | `text-embedding-3-small`, `text-embedding-3-large`, local `all-MiniLM-L6-v2`, BGE-small | Batch size; embed chunk alone or header + chunk | Hit rate, MRR, cost, index time, storage, truncated chunks |
| Store | NumPy brute force (Week 6), Chroma (M2 brief), Qdrant (weekly labs) | Distance measure, metadata filter | Hit rate must be identical across stores; query latency |
| Retrieve | Dense; BM25; hybrid with reciprocal rank fusion; hybrid with weighted sum | Top-k, candidates per retriever, fusion constant, weight, metadata filter such as `status = current` | Hit@k, MRR, recall@k, latency per sub-step |
| Rerank | None; cross-encoder `ms-marco-MiniLM-L-6-v2`; LLM as reranker | Candidates in (10 or 20), results kept (3 or 5) | Hit@3 before and after, added latency |
| Rewrite the query | None; HyDE; multi-query; step-back; decomposition for cross-document questions | Number of rewrites, temperature | Hit-rate change by question type, extra cost and latency, keep/drop verdict |
| Generate | Prompt variants (default, strict, concise, no-citation); answering model; output forced into the `Answer` schema | Temperature, chunks passed to the model, citation format, abstention threshold, refusal wording | Judge scores, grounded-and-cited rate, abstention accuracy, cost, latency |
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
| MCP versus direct | Tools called directly versus through an MCP server | Overhead in ms and %, KPIs unchanged | W23–24 |

## 7. Golden Set Studio

- **Coverage map**: which documents and sections have questions, against the 8 easy / 8 medium / 4 hard mix.
- **Question candidates**: the model proposes questions with the source section and the supporting sentence. You accept, edit or reject.
- **Ideal answers**: you write them with the source passage shown alongside. Each answer records its origin. In capstone mode only human-written answers are allowed; in client mode drafted answers are allowed and marked.
- **Complexity tags per question**: difficulty, number of documents needed, type (lookup, cross-document, refusal, escalation, superseded-version trap), whether the answer sits in a table, word overlap between question and source (predicts keyword versus embedding search), and the planted defect it exercises (D1–D7 from your corpus design).
- **Checks**: a closed-book test flags questions the model answers without retrieval; a warning fires if the naive pipeline scores 20/20, which the M2 guide treats as a sign the set is too easy.
- **Two sets**: the graded 20 stay fixed. A larger development set is for tuning, so that dozens of settings are not tuned against the same 20 questions that are reported.

## 8. Experiment loop and decision rule

1. Capture a baseline run.
2. Copy it and change one setting, or sweep one setting across several values.
3. Compare: KPI table with a difference column, then a per-question list marked fixed / broke / same.
4. Open any question to see its trace: embed, cache, retrieve, rerank, prompt, generate, with timings, scores and the failure bucket (retrieval, generation, prompt, infrastructure).
5. Record the decision and move to the next stage.

Decision rule, as the course teaches it: hit rate first, then cost, then latency; take the cheapest configuration within one or two questions of the best. With 20 questions each one is five points, so a one-question change is treated as noise unless it repeats.

Run store (`results.db`): `runs` (label, configuration, configuration hash, corpus version, fake or live, golden-set hash, verdict), `question_results` (answer, retrieved items, hit, rank, judge scores, cost, latency per stage, cache hit), `decisions` (stage, chosen run, rejected runs, reason).

## 9. Screens

| Screen | Purpose |
|---|---|
| Project | Corpus overview: documents, sizes, topics, versions, metadata |
| Golden set | The studio in section 7 |
| Chunking lab | Strategies side by side, size chart with the embedder's limit, chunk viewer with neighbours |
| Embedding and index lab | Models and stores compared |
| Retrieval lab | Dense, keyword, hybrid, rerank, query rewriting |
| Generation lab | Prompts, models, abstention |
| Runs and compare | All runs, A/B difference, per-question changes, record a decision |
| Question inspector | One question through the whole pipeline |
| KPI dashboard | Eight KPIs over time; export snapshot and evidence tables |
| Agent lab | The comparisons in section 6 |
| Ask | Chat against the promoted configuration through `/ask` |

## 10. Build order

Each phase ends with something usable on screen. Graded files are written first within each phase.

| # | Phase | Done when | Covers |
|---|---|---|---|
| 1 | Foundations: project folder, registry, configuration, run store, fake mode, Project screen | The app opens and shows the corpus; tests pass offline | — |
| 2 | Golden Set Studio, plus the M1 code items (`Answer` schema, `/ask` skeleton with auth and middleware, fake baseline evaluation) | 20 questions authored; `run_rag_eval.py --fake --label baseline` writes a run | M1 |
| 3 | Thin end-to-end baseline: fixed chunks, small embeddings, dense top-3, default prompt, retrieval metrics; Runs and Question inspector screens | A real `wk6-naive` run shows hit rate, cost and latency per question | M2 item 1 |
| 4 | Chunking lab | Strategies compared on the golden set; one chosen and recorded | M2 item 2 |
| 5 | Embedding and store lab | Model and store chosen; store-swap check passes | M2 items 3–4 |
| 6 | Retrieval lab: keyword, hybrid, rerank, query rewriting, filters | Retrieval configuration chosen with per-question evidence | M2 item 5 |
| 7 | Generation lab, judge, eight-KPI dashboard | All measurable KPIs are real numbers | M2 item 7 |
| 8 | Cache, knowledge-base lifecycle, exports, milestone packaging | Cold/warm comparison; snapshot and evidence exports; M2 folder builds | M2 items 6, 8–10 |
| 9 | Agent lab 1: tools, raw loop, failure defences, memory | Tool success live; 5/5 failure survival | M3 items 1–3 |
| 10 | Agent lab 2: LangGraph, planner, human approval, injection defence | Five attack scenarios tested; escalation rate live | M3 items 4–9 |
| 11 | Architecture comparisons: multi-agent, MCP | Two side-by-side KPI tables with verdicts | M4, M5 |
| 12 | Later: PDF ingestion lab with the 392-page procurement manual as a second project; observability, cost engineering and deployment as Weeks 25–30 arrive | — | Weeks 25–30 |

## 11. Where the course material disagrees, and what this plan does

| Conflict | Plan |
|---|---|
| Vector store: Chroma (M2 brief) versus Qdrant (weekly labs, Mini Projects 2–3) | Chroma as the graded default; Qdrant kept as a switchable option |
| Hybrid fusion: weighted, α = 0.6 (M2 guide) versus reciprocal rank fusion, k = 60 (Week 9) | Both are options; choose by measurement |
| Rerank input: 10 candidates (notebooks) versus 20 (deck) | A setting to sweep |
| Retrieval hit rate: source document in top-3 (M2 guide) versus correct chunk in top-k (Week 12) | Report document-level as the KPI and section-level as the stricter supporting number |
| Judge rubric: faithfulness / relevance / completeness (M2 brief) versus accuracy / groundedness / format (Weeks 5, 11) | Implement the brief's three |
| Golden set file and fields differ between slides and brief | Follow the brief: `data/golden_set_full.jsonl`, ids `q01…q20`, plus `difficulty` and `expected_sources` |
| One living ADR 0001 (labs) versus numbered ADRs 0001–0005 (briefs) | Numbered ADRs as graded; ADR 0001 also updated at each milestone |
| Models: `gpt-4o-mini` / `gpt-4o` (briefs) versus `gpt-5-mini` (Week 13+ code) | Configurable; brief's models as default |

## 12. Risks

- **Tuning to 20 questions.** Many settings against a small set will fit noise. The development set and the repeat rule in section 8 are the guard.
- **Scope.** The workbench is larger than what is graded. Graded files come first in every phase, and any phase can stop at "graded part done".
- **Heavy optional dependencies.** The cross-encoder and local embedding models pull in PyTorch (several GB). They are optional extras; the app runs without them.
- **Spend.** Re-embedding the corpus costs about two cents. The `gpt-4o` judge is the main cost; caching and 5-of-20 sampling keep it small.
- **Backfilled weekly snapshots.** The Week 6–12 snapshots would be produced now, one per pipeline stage. They should say so plainly.

## 13. Decisions needed from you

1. **Deadlines and status.** Which milestones have you submitted, and what is due next? This decides whether phases 2–8 are compressed.
2. **Golden set.** No `golden_set_full.jsonl` exists in the repo. Is there a locked set elsewhere, or do we author it in phase 2?
3. **Vector store.** Chroma as the graded default with Qdrant as an option (recommended), or Qdrant throughout?
4. **Where the project lives.** `Capstone/eka/` in this repo for now, split into its own repository when you want to show it at work (recommended), or a separate repository from the start?
5. **Screens.** Streamlit (recommended: already installed, used in Week 3 and the October master class), or something heavier?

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
