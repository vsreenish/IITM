# AI-RAG · Week 21 — Activity: The Coordination-Failure Drill

> **Mandatory hands-on · ~35–45 min.** Coordination failures are invisible until you can name
> them. In this drill you **diagnose** broken multi-agent traces, **match the defense**, and
> **choose the right primitive / communication mechanism**. The habit: *most multi-agent
> failures are coordination failures — recognise the mode, apply the defense.*

Reference vocabulary:
- **Failure modes:** **deadlock** (mutual wait), **cascade** (bad output propagates), **circular
  delegation** (A→B→A loop), plus the **MAST** categories — *specification/design*,
  *inter-agent misalignment*, *task verification*.
- **Defenses:** timeout+abort · validate-output · max-depth guard · lock/lease · consensus ·
  explicit conflict-resolution rule.

---

## Part 1 — Diagnose 6 broken traces

For each symptom, name the **failure mode**, the **MAST category**, and the **defense**.

| # | Symptom (what you observed in the trace) | Failure mode | MAST category | Defense |
|---|---|---|---|---|
| 1 | The system hung; A was waiting for B's result, B for A's | | | |
| 2 | The final answer was wrong; the summariser used a research result that was empty | | | |
| 3 | It ran to `recursion_limit`; the supervisor kept re-routing to the same worker | | | |
| 4 | Two workers both wrote `answer`; only the last one survived | | | |
| 5 | Worker B ignored A's finding and produced a conflicting result | | | |
| 6 | The aggregator accepted a malformed worker output with no check | | | |

## Part 2 — Pick the communication + primitive

**(a)** A system runs 3 workers **in parallel** that each append findings to a shared list.
Which state mechanism prevents corruption — a plain field, or a **reducer**? Why?

**(b)** Two workers occasionally try to write the **same shared `final_answer` slot**. Which
primitive do you add — a **lock**, a **lease**, **consensus**, or **arbitration** — and why?
What changes if a worker can **crash mid-write**?

**(c)** Your two agents run in **one LangGraph app**. Do you need the **A2A protocol** to let
them talk? When *would* you?

## Part 3 — Apply to your capstone

Name the **one coordination failure** your capstone is most exposed to (multi-agent path) or your
tool chain is most exposed to (single-agent path — hint: cascade). State the **defense** you'll
add and where, and your **explicit conflict-resolution rule** if two components can disagree.

---

## What to submit
1. The completed **6-row diagnosis table** (Part 1).
2. Your **communication + primitive** answers with reasons (Part 2).
3. Your **capstone** exposure + defense + conflict rule (Part 3).

## Done when…
- [ ] All 6 traces diagnosed (mode + MAST category + defense).
- [ ] Reducer-vs-field, the right primitive (+ the crash case), and the A2A question answered.
- [ ] One capstone coordination exposure named, with a defense and a conflict-resolution rule.

*Why this matters:* the lab injects these failures into your capstone and defends them. This
drill is the recognition muscle — **name the mode, reach for the defense.** Notebook 2's
inject→observe→fix→verify cells let you confirm each defense actually works.
