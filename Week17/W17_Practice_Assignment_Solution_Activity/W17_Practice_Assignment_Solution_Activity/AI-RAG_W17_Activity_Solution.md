# AI-RAG · Week 17 — Activity Solution (Facilitator)

> Answer key for the HITL-pattern drill. Grade the **reasoning**, not just the letter — the
> goal is the habit *"reversible → auto, irreversible → gate,"* not a memorised table.

---

## Part 1 — The decisions (answer key)

| # | Action | Answer | Pattern | Why |
|---|---|---|---|---|
| 1 | `search_web(query)` | **AUTO** | Reversible-vs-irreversible | reversible, read-only, low blast radius — gating it just annoys the user |
| 2 | `send_email(to, body)` | **GATE** | Approval gate (+ audit) | irreversible — you can't un-send; a wrong recipient/body is a real incident |
| 3 | `query_sql` (read-only) | **AUTO** | Reversible-vs-irreversible | a `SELECT` changes nothing; safe to run automatically |
| 4 | `delete_record(id)` | **GATE** | Approval gate (+ audit) | irreversible data loss — the canonical thing to gate |
| 5 | `charge_card(amount)` | **GATE** | Approval gate (+ audit) | irreversible + financial — always a human in the loop |
| 6 | Answer at **55% confidence** | **GATE** | Confidence threshold | below a threshold (e.g. 0.7), route to a human rather than guess |
| 7 | Request **out of scope** | **GATE** | Escalation (KPI #8) | the agent hands off; a well-scoped agent knows its limits |

**Grading (out of 7):** 1 point per row for the correct AUTO/GATE **with a sound reason**.
The *pattern* name is secondary — accept a reasonable pattern if the reasoning is right (e.g.
row 6 as "escalation" is fine; row 7 as "confidence threshold" is fine — they overlap). A
correct letter with a hand-wavy reason scores 0.

Common confusions:
- **Gating `search_web` / read-only `query_sql`.** Over-gating. Reversible, low-risk actions
  should run automatically — every needless gate trains users to click "approve" blindly
  (approval fatigue), which defeats the point.
- **Auto-running `send_email` / `delete` / `charge`.** The classic wrong call — these are
  irreversible; "the agent was usually right" is not good enough when it can't be undone.
- **Treating low confidence as a hard error.** It's a *routing* signal (escalate), not a crash.

## Part 2 — The audit fields (model answer)

Log, per approval decision: **timestamp**, **user_id** (who approved/rejected),
**tool_name**, **args** (what exactly was requested), and **decision** (approved/rejected) —
ideally plus the **resulting_action**. Compliance (W28) cares because irreversible actions
taken on a user's behalf must be **attributable and reviewable** after the fact — "who
authorised this, when, and what happened" is a legal/audit requirement, not a nicety. Full
marks name the fields **and** the attributability rationale.

## Part 3 — Capstone gate (holistic rubric)

No single right answer — grade the **reasoning against the reversibility test**. A strong
submission:
- names a specific tool in *their* capstone,
- correctly classifies it reversible vs irreversible,
- picks the pattern(s) — approval gate for irreversible; confidence/escalation where judgment
  is uncertain — plus an audit trail,
- gives **one** clear reason a human should make the final call.

| Band | What it looks like |
|---|---|
| **Strong** | Correct table with sound reasons; audit fields + compliance rationale; a capstone tool gated on the reversibility test |
| **Adequate** | Mostly correct table; reasons thin; capstone call reasonable but lightly argued |
| **Needs work** | Over-gates reversible actions or auto-runs irreversible ones; audit fields vague; "it depends" with no decision — assign a 1:1 |

## The teaching point

In the lab, learners gate **one** risky tool with an approval gate + audit trail. This drill
is the reasoning behind *which* tool and *which* pattern. The habit — **"if you can't undo
it, a human decides"** — is the most useful HITL takeaway from W17, and it's exactly the
discipline W28 (governance) builds on. HITL is for *safe* agents, not weak ones.
