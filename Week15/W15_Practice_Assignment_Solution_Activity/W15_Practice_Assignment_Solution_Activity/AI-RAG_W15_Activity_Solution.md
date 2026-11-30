# AI-RAG · Week 15 — Activity Solution (Facilitator)

> Answer key for the memory-honesty drill. Numbers are the shipped offline example
> (`scripts/memory_eval.py`) — deterministic. Grade the **reasoning**, not just the
> label; the goal is the "prove it before adopting" habit.

---

## Part 1 — The effect table (answer key)

| ID | Kind | Effect | Why | Defence |
|----|------|--------|-----|---------|
| Q1 | preference | **helps** | ON has `preferred_format` → personalised (correct); OFF is generic (wrong) | keep — a stable preference |
| Q2 | preference | **helps** | same — the stored format makes the answer right | keep — a stable preference |
| Q3 | stateless | **neutral** | arithmetic; memory irrelevant to the answer, ON just adds tokens | don't add memory for this |
| Q4 | stateless | **neutral** | a KB count; memory adds nothing but cost | don't add memory for this |
| Q5 | stateless | **neutral** | a fixed policy fact; no benefit from memory | don't add memory for this |
| Q6 | stateless | **neutral** | a units conversion; stateless | don't add memory for this |
| Q7 | stateless | **neutral** | an acronym; stateless | don't add memory for this |
| Q8 | stale | **hurts** | ON uses a stale `current_project` → wrong; OFF asks for the current value → right | don't store changing state |
| Q9 | stale | **hurts** | ON trusts a closed office assignment → wrong; OFF confirms → right | don't store changing state |

**Grading (out of 9):** 1 point per row for the **correct effect** — but award it only
if the **why** is right too. A correct label with a wrong reason ("Q8 hurts because
the tool failed") scores 0: the point of the drill is understanding *why* memory
helped or hurt, not pattern-matching the answer.

Common confusions:
- **Q3–Q7 marked "hurts."** Cost went up, but correctness didn't drop — so the effect
  is *neutral* (with a cost penalty), not *hurts*. Reserve "hurts" for a wrong answer.
- **Q8/Q9 marked "neutral."** The stored fact made the answer *wrong* — that's the
  definition of hurts. Staleness is the most dangerous memory failure.
- **Q1/Q2 marked "neutral."** Without memory the answer is in the wrong format, which
  the golden label scores incorrect — so memory genuinely *helped*.

---

## Part 2 — Reading the verdict (answer key)

From `compare`: **correctness ON = 0.78, OFF = 0.78** (a wash) · **prompt cost +47%**
with memory on · **helps 2 / hurts 2 / neutral 5**.

A full-marks reading says: *memory did not improve overall correctness and made every
call ~47% more expensive. It helped only on the two preference questions and actively
hurt on the two stale-context ones. Net: no accuracy gain, a clear cost loss.*

**Verdict:** **LIMITED / DROP for general use.** Keep memory only scoped to stable
preference facts (e.g. `preferred_format`); never use it for changing state, where
staleness causes wrong answers. "Drop entirely" is also defensible on these numbers.

---

## Part 3 — Capstone decision (holistic rubric)

No single right answer — grade the **reasoning against the four criteria**. A strong
submission:

- names its **repeat-question rate** (do users return? if not → low-repeat anti-pattern);
- distinguishes a **stable** fact worth keeping (a preference) from **changing** state
  that will go stale (current project/ticket/office);
- flags any **PII** it would persist (→ scope it out; W28 for compliance);
- lands a **keep / drop / limited** call tied to **one concrete number or fact**, not
  a vibe.

| Band | What it looks like |
|---|---|
| **Strong** | Correct table + reasons; verdict reading cites the wash-on-accuracy / +47%-cost; capstone call names a specific criterion and one number |
| **Adequate** | Mostly correct table; verdict directionally right; capstone call reasonable but thinly justified |
| **Needs work** | Labels without reasons; "keep memory" with no evidence; ignores cost or staleness — **the exact miss the week targets**; assign a 1:1 |

## The teaching point

The honest outcome here is *memory helps on a few, hurts on some, costs more on the
rest* — so it's scoped, not adopted wholesale. A learner who concludes "drop memory,
the data says it hurts" has **succeeded**: that's the W4 + W11 evaluation discipline
applied to a feature, and the honest ADR entry is the portfolio artifact. Watch for
anyone who decided *without* running the comparison — that's the habit to correct.
