# AI-RAG · Week 22 — Activity Solution (Facilitator)

> Answer key for the debugging drill. Grade the **reasoning** — the goal is *reproduce first,
> trace to the origin, fix at the source*, not memorising steps.

## Part 1 — Localize the failure (answer key)

**(a) Step 1 (`research/search`)** is the origin — it's the **first tool step with an empty
output**. Everything after it (writer, finalize) is a **downstream symptom** of that empty result.
**(b) The writer is not the bug** — it produced empty output *because* it received empty findings
from research. Fixing the writer would mask the real cause; the search (or the corpus/query) is
the problem. *(This is the core multi-agent trap: the symptom is late, the cause is earlier.)*
**(c) Record the run and replay it** — record the decisions once, then replay them so the failure
reproduces **deterministically every time** (temperature=0 alone won't do it). Only then can you
debug reliably.

**Grading (Part 1, 3 pts):** 1 pt origin = step 1 (first empty tool output) · 1 pt "writer is
downstream, not the cause" · 1 pt "record + replay for deterministic reproduction."

## Part 2 — Fix + cost (model answers)

**(a)** **Validate research's output before the writer uses it** (a validation guard at the
research → writer boundary): if `findings` is empty, block/escalate instead of cascading. That's
where the defense goes — at the boundary, not in the writer.
**(b)** 40 `research/search` calls for a one-line question points at a **retry loop or circular
delegation** (W21) — the agent keeps re-searching. **Remediation: a tool budget** (cap search
calls) and/or **max-iter** on the loop. (Plan-length cap fits if the *planner* is over-generating
steps.) Full marks name a runaway-loop mode **and** a matching cap.
**(c)** You can't diff exact text because the agent is **non-deterministic** (same input → varied
wording). Compare **structural equivalence** instead: *did it call the same tools in the same
order?* — golden traces replayed against new code.

## Part 3 — Capstone (holistic rubric)

No single right answer — grade against the workflow + honest estimates. Strong submissions:
- pick a **real** failure (multi-agent: often cascade or a runaway loop; single-agent: a tool
  returning bad data feeding the next tool),
- give a concrete **5-step workflow**: reproduce (record/replay), trace (JSON-lines → find the
  stage), isolate (which agent/tool), fix (the specific guard), verify (replay the golden trace),
- give **plausible** load/cost numbers (a concurrency where it breaks + a cost/10k estimate) —
  they'll confirm with real Locust.

| Band | What it looks like |
|---|---|
| **Strong** | Origin correctly localized + reproducibility via replay; the right guard at the right boundary; runaway-loop diagnosis + a cap; structural-equivalence regression; a concrete 5-step workflow + sensible load/cost estimates |
| **Adequate** | Origin right; Part 2 mostly right; workflow present but thin; estimates rough |
| **Needs work** | Blames the writer (the symptom); "add more agents"/"bigger model" as a fix; exact-text regression; no workflow — 1:1 before W23 |

## The teaching point

The lab consolidates M4; this drill builds the debugging reasoning first. The durable habits:
**reproduce with record/replay before you debug**; **trace to the *origin* (the first bad
output), not the symptom**; **fix at the source boundary**; **cost outliers point at bugs**; and
**regression = structural equivalence**. That discipline is what makes the hardest systems in the
course debuggable — and it's exactly what a strong DR #4 demonstrates.
