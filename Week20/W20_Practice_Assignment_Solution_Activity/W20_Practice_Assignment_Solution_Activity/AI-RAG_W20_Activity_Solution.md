# AI-RAG · Week 20 — Activity Solution (Facilitator)

> Answer key for the role-design drill. Grade the **reasoning**, not just the letters — the goal
> is the habit *"partition the tools, define the contracts, delegate the hand-offs; bad roles —
> not bad orchestration — cause most multi-agent failures."*

Recall the checks: **role bleed** = a tool owned by >1 agent; **coverage gap** = a *needed* tool
owned by no agent. Clean design = zero of each.

---

## Part 1 — Diagnose the broken design (answer key)

The proposed design, with needed tools `{search_web, query_db, draft, fact_check, cite}`:

| Agent | Tools owned |
|---|---|
| Researcher | `search_web`, `query_db`, `draft` |
| Writer | `draft`, `search_web`, `cite` |
| Editor | `revise` |

**(a) Role bleed** (owned by >1 agent):
- **`draft`** → Researcher **and** Writer
- **`search_web`** → Researcher **and** Writer

**(b) Coverage gap** (needed, owned by nobody):
- **`fact_check`** → nobody owns it (Editor has `revise`, not `fact_check`)
- *(`cite` is owned by Writer ✓; `query_db` by Researcher ✓ — those are covered.)*

So: **2 role bleeds** (`draft`, `search_web`) and **1 coverage gap** (`fact_check`). Full marks
name exactly these. *(A common miss: flagging `revise` as a problem — it isn't in the needed set,
so it's just an extra, not a gap.)*

## Part 2 — The fix (reference)

One clean partition (any partition with **zero bleed, zero gap** is correct):

| Agent | OWNS | Does NOT do | Hands off to |
|---|---|---|---|
| **Researcher** | `search_web`, `query_db` | write or cite | passes findings → Writer |
| **Writer** | `draft`, `cite` | search or fact-check | passes draft → Editor |
| **Editor** | `revise`, `fact_check` | search or draft | returns final → supervisor |

→ `role_bleed = none`, `coverage_gap = none` (every needed tool owned exactly once).

**The delegation answer:** when the Writer needs a fresh search, it **delegates to the Researcher**
(a hand-off) — it does **not** call `search_web` itself. `search_web` lives **only** in the
Researcher's tool set. (Giving the Writer `search_web` is exactly how role bleed comes back.)

**Grading (Parts 1–2, out of 6):** 2 pts correct bleed list · 1 pt correct gap · 2 pts a fix with
zero bleed/gap + three contracts · 1 pt the delegation answer (delegate, not call the tool).

## Part 3 — Pattern + capstone (holistic)

**(a) Which pattern for the report system?** Accept **sequential pipeline** *or* **supervisor-
worker** with a sound reason:
- **Sequential pipeline** — the work has a fixed order (research → write → edit); an assembly line
  fits cleanly. *Best answer* notes the honest follow-up: a fixed-order report is often better as
  **one agent with tools** (the W19 callback) — multi-agent may be over-engineering here.
- **Supervisor-worker** — defensible if a supervisor decides routing / aggregates / handles
  retries.
- **Not swarm** (no need for dynamic peer handoffs) and **not debate**. Mark down "swarm/debate"
  unless strongly justified.

**(b) Capstone tool map** — no single right answer; grade on: **zero role bleed, zero coverage
gap**, a contract per agent (or, single-agent path, 2–3 new tools each cleanly scoped with no
overlap against existing tools). A strong single-agent answer shows the *same* partitioning
discipline applied to one agent's tool set.

| Band | What it looks like |
|---|---|
| **Strong** | Exact bleed/gap diagnosis; a zero-bleed/zero-gap fix with contracts + the delegation answer; pattern chosen with a reason (bonus: the "maybe one agent with tools" insight); capstone map is clean |
| **Adequate** | Mostly correct diagnosis; fix works but contracts thin; pattern reasonable; capstone map has a minor bleed/gap |
| **Needs work** | Misses a bleed or the gap; fix still overlaps; "shared tools are fine"; picks swarm/debate with no reason — 1:1 |

## The teaching point

The lab builds a supervisor-worker (or better tools); this drill is the discipline that keeps it
working. **Tool partitioning *is* role design** — one tool, one owner; hand-offs are delegation,
not shared tools; every needed step is somebody's explicit job. Notebook 1's `role_bleed` /
`coverage_gap` checkers confirm a clean design has **zero of each**.
