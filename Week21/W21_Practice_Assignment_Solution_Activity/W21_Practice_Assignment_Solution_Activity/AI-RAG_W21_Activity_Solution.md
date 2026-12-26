# AI-RAG · Week 21 — Activity Solution (Facilitator)

> Answer key for the coordination-failure drill. Grade the **reasoning** — the goal is *recognise
> the mode, reach for the defense*, not memorising a table.

## Part 1 — Diagnosis (answer key)

| # | Symptom | Failure mode | MAST category | Defense |
|---|---|---|---|---|
| 1 | A waits for B, B waits for A; system hangs | **Deadlock** | inter-agent misalignment | **timeout + abort** |
| 2 | Summariser used an empty research result; answer wrong | **Cascade** | task verification (error propagation) | **validate output before passing** |
| 3 | Ran to `recursion_limit`; supervisor re-routes same worker | **Circular delegation** | specification/design (unaware of termination) | **max-depth guard** |
| 4 | Two workers wrote `answer`; only the last survived | **Last-write-wins** (state corruption) | specification/design | **namespace per worker / reducer** |
| 5 | B ignored A's finding; conflicting result | **Inter-agent misalignment** (ignored peer input) | inter-agent misalignment | explicit hand-off + **conflict-resolution rule** |
| 6 | Aggregator accepted malformed output, no check | **Missing verification** (→ cascade) | task verification | **validate / structured-output check** |

**Grading (out of 6):** 1 pt per row for the **mode + defense** with a sound reason; the MAST
category is secondary (accept close calls — e.g., #1 as misalignment *or* a coordination
breakdown). A correct mode with a hand-wavy defense scores 0.

Common confusions: calling #2 or #6 "deadlock" (they're cascade/verification — nothing is
*stuck*); calling #4 a "bug in the model" (it's a state-design issue — last-write-wins); missing
that #3 maps to MAST's "unaware of termination conditions."

## Part 2 — Communication + primitive (model answers)

**(a) Reducer.** Parallel workers appending to a plain field hit **last-write-wins** (or, in
LangGraph, an `InvalidUpdateError` for concurrent writes). A **reducer**
(`Annotated[list, operator.add]`) merges concurrent writes safely — that's exactly what reducers
are for.

**(b) A lock** (only one writer at a time on the shared slot). **If a worker can crash mid-write,
upgrade to a lease** (lock + timeout) so the slot doesn't stay locked forever — *"a lease-based
lock to prevent stuck workers."* Consensus/arbitration are overkill here (there's no
*disagreement* to resolve, just a write conflict). Full marks name the lock **and** the
lease-on-crash upgrade.

**(c) No** — two agents in **one LangGraph app** coordinate via **shared state**; you don't need
A2A. You'd reach for **A2A when you cross a boundary** — a different framework, a different team's
service, or a different vendor's agent — i.e., the **interoperability** layer, not intra-app.

## Part 3 — Capstone (holistic rubric)

No single right answer — grade against the recognise-and-defend habit. Strong submissions:
- name a **specific** exposure (multi-agent: often circular delegation or cascade; **single-agent:
  cascade** — tool A's bad output feeds tool B),
- give the **matching defense** and *where* it goes (which edge / node / tool boundary),
- state an **explicit conflict-resolution rule** if two components can disagree (vote / priority /
  arbitration) — not "it'll be fine."

| Band | What it looks like |
|---|---|
| **Strong** | 6/6 diagnosis with reasons; reducer + lock/lease (+ crash case) + the A2A "only across boundaries" answer; a specific capstone exposure with a defense and a conflict rule |
| **Adequate** | Most modes right; Part 2 mostly right; capstone exposure named but defense/rule thin |
| **Needs work** | Confuses cascade/deadlock; "bigger model" as a defense; over-reaches for A2A intra-app; no conflict rule — 1:1 before W22 |

## The teaching point

The lab injects these into the learner's own system; this drill builds the recognition first.
The durable habits: **name the failure mode → apply its defense**; **reducer/namespace for state,
lock/lease for write conflicts, consensus/arbitration only for real disagreement**; and **make
conflict resolution explicit**. That recognition is exactly what W22's debugging lab builds on.
