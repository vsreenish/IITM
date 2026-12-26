# MP5 · Agent Crew — A Multi-Agent Workflow
### Phase 4 mini-project · ~7–9 hours · graded generously (completion over correctness)

## The idea
You've spent Phase 4 learning multi-agent systems — and, just as importantly, **when not to use
them**. This mini-project is your multi-agent portfolio piece: a small **crew** that collaborates
to produce a **reviewed** output, with clear **roles** and **handoffs** — plus an honest
reflection on whether one agent with tools would have done the job.

The crew is **planner → worker → reviewer**:
- **Planner** — decomposes the task into the **topics to research** (which the worker then researches — the plan drives the work).
- **Worker** — researches and drafts (and **revises** when the reviewer asks).
- **Reviewer** — checks the draft against criteria and either **approves** it or **sends it back**
  with feedback — a real **review loop**, capped by a **max-revision guard** (so it can't loop
  forever).

Built with **LangGraph** (your Phase-4 tool), **fully offline** — no API key. A provided wiring
turns your four functions into a working crew; your job is the roles + the handoff logic.

## What you build
Open **`AI-RAG_MP5_Notebook_Starter.ipynb`** and implement four functions (the TODOs):

1. **`planner`** — return the **research topics** the task mentions (a list the worker consumes).
2. **`worker`** — first pass: research **each planned topic** + draft; later passes: **revise** per
   the reviewer's feedback (e.g. add a title).
3. **`reviewer`** — approve only if the draft meets the criteria (has a title **and** is grounded
   in the research); else return feedback naming what's missing.
4. **`route`** — the handoff after review: **revise** (→ worker) or **finish** (→ END), respecting
   `MAX_REVISIONS`.

Then **Restart & Run All** — you should see the plan **drive the worker**, the crew **reject → revise → approve**, a **measured** comparison (crew vs a real single-agent — calls, latency, cost, quality), and a **failure scenario** where the guard stops an unsatisfiable loop.

## What to submit
1. Your **completed starter notebook**, run top to bottom (all cells green), showing the review
   loop: **reject → revise → approve**.
2. **One extension of your own** — a second review criterion, a second worker, or your own task —
   shown working.
3. **The reflection (Section 6, graded):** in 3–5 sentences, **would a single agent with a good
   prompt have sufficed here?** Use the **measured** numbers. When *does* a crew earn its keep?

*Stretch (optional):* add a **genuinely parallel** second worker, or swap one node's body for a **real LLM** call (same graph) and compare real tokens/cost.

## How it's graded
Light and encouraging — see `AI-RAG_MP5_Rubric.md`. The goal is the **feel of building a crew
that collaborates and self-reviews** — and the **honest judgment** about whether you needed one.
"Simplest tool wins" is the thread of the whole course; showing you can weigh it is the point.

*A reference solution (`AI-RAG_MP5_Notebook_Solution.ipynb`) is available to instructors.*
