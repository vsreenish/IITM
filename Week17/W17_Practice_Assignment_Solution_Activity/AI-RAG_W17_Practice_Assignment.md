# AI-RAG · Week 17 — Activity: The HITL-Pattern Drill

> **Mandatory hands-on · ~30–40 min.** The human-in-the-loop recurring thread in practice.
> For each tool/action, decide **whether to gate it** and **which HITL pattern** to apply —
> and **justify it in one line**. The habit this builds: *reversible actions run
> automatically; irreversible ones pause for a human.*

The five HITL patterns: **(1) Approval gate** · **(2) Confidence threshold** ·
**(3) Escalation** · **(4) Reversible-vs-irreversible** (the axis for *what* to gate) ·
**(5) Audit trail**. The key question for each action: *if the agent gets this wrong, can we
undo it?* If yes → auto-run. If no → gate it, and log the decision.

---

## Part 1 — Gate it or not? Which pattern?

For each action, mark **AUTO** (run without asking) or **GATE** (require human approval),
name the **primary HITL pattern** you'd apply, and give a one-line why. This is your
submission.

| # | Action | AUTO / GATE | Pattern | Why (one line) |
|---|---|---|---|---|
| 1 | `search_web(query)` | | | |
| 2 | `send_email(to, body)` | | | |
| 3 | `query_sql` (read-only `SELECT`) | | | |
| 4 | `delete_record(id)` | | | |
| 5 | `charge_card(amount)` | | | |
| 6 | Answer a question the agent is **55% confident** about | | | |
| 7 | A request **outside the agent's scope** (e.g. legal advice) | | | |

## Part 2 — The audit question

Pattern 5 (audit trail) applies to **every gated action**. In one or two sentences: what
five fields would you log for each approval decision, and **why does compliance (W28) care**?

## Part 3 — Apply it to your capstone

Name **one** tool in *your* capstone that you'll put behind an approval gate. State: (a) is
it reversible or irreversible, (b) which pattern(s) you'll use, and (c) the one reason a
human — not the agent — should make the final call.

---

## What to submit

1. The completed **seven-row table** (Part 1) — AUTO/GATE + pattern + a one-line why each.
2. Your **audit-fields** answer (Part 2).
3. Your **capstone gate** decision (Part 3).

## Done when…

- [ ] All seven actions decided with a defensible one-line reason.
- [ ] The five audit fields named, with the compliance rationale.
- [ ] One capstone tool chosen to gate, with reversibility + pattern + the deciding reason.

*Why this matters:* in the lab you gate **one** risky tool with an approval gate + audit
trail. This drill is the reasoning behind *which* tool and *which* pattern — and
"reversible → auto, irreversible → gate" is the single most useful HITL habit from W17
(it deepens into full governance in W28).
