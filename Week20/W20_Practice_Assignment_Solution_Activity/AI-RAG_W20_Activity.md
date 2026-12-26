# AI-RAG · Week 20 — Activity: The Role-Design Drill

> **Mandatory hands-on · ~30–40 min.** The production-critical skill in practice. Take a
> multi-agent design with **bad roles**, diagnose the problems, **fix the tool partition**, and
> pick the right pattern. The habit this builds: *bad role boundaries — not bad orchestration —
> cause most multi-agent failures.*

Two failure modes to hunt: **role bleed** (a tool owned by >1 agent → ambiguous routing,
duplicated work) and **coverage gap** (a needed tool owned by nobody → a step silently doesn't
happen). Clean design = **zero of each**: every tool has exactly one owner; every needed tool is
owned. Hand-offs are **delegation** (agent → agent), not shared tools.

---

## Part 1 — Diagnose a broken design

A team proposed this **"research report"** multi-agent system. Needed tools:
`{search_web, query_db, draft, fact_check, cite}`.

| Agent | Tools it owns |
|---|---|
| **Researcher** | `search_web`, `query_db`, `draft` |
| **Writer** | `draft`, `search_web`, `cite` |
| **Editor** | `revise` |

**(a)** List every **role bleed** (which tools are owned by more than one agent?).
**(b)** List every **coverage gap** (which *needed* tools does nobody own?).

## Part 2 — Fix it

Rewrite the table so **role bleed = none** and **coverage gap = none**. Every needed tool gets
exactly one owner; give each agent a one-line **contract** (owns / does NOT do / hands off).

| Agent | OWNS | Does NOT do | Hands off to |
|---|---|---|---|
| Researcher | | | |
| Writer | | | |
| Editor | | | |

> Then state the **hand-off** for "the Writer needs a fresh search": does the Writer call
> `search_web`, or **delegate to the Researcher**? (One is right.)

## Part 3 — Pick the pattern + apply to your capstone

**(a)** For this report system, which pattern fits — supervisor-worker, sequential pipeline, or
swarm? Why?
**(b)** For **your** capstone (either path): name your agents (or tool groups), list the tools
each owns, and confirm there's **no role bleed and no coverage gap**. If single-agent path:
which 2–3 tools will you add, and is each cleanly scoped (no overlap with an existing tool)?

---

## What to submit
1. Part 1: the role-bleed list + coverage-gap list.
2. Part 2: the fixed table (zero bleed, zero gap) + the three contracts + the delegation answer.
3. Part 3: the pattern choice (with a reason) + your capstone tool map (bleed/gap-free).

## Done when…
- [ ] Every role bleed and coverage gap in the broken design is identified.
- [ ] Your fix has **zero** bleed and **zero** gap, with a contract per agent.
- [ ] You picked a pattern with a reason and applied the discipline to your own capstone.

*Why this matters:* the lab builds a supervisor-worker (or better tools). This drill is the
reasoning that keeps it from failing — **partition the tools, define the contracts, delegate the
hand-offs.** Notebook 1's `role_bleed` / `coverage_gap` checkers will confirm your answers.
