# AI-RAG · Week 16 — Activity Solution (Facilitator)

> Answer key for the deterministic-vs-agentic drill. Grade the **reasoning**, not just the
> letter — the goal is the "default to deterministic" habit, not memorising a table.

---

## Part 1 — The classification (answer key)

| # | Concern | Answer | Why |
|---|---|---|---|
| 1 | PII scrubbing before any LLM call | **D** | must be enforced *every* time; a rule (or Presidio) does it deterministically — an LLM would occasionally miss one |
| 2 | Tool selection | **A** | genuine judgment about an ambiguous question — exactly what an LLM is for |
| 3 | Cost cap | **D** | a hard business rule; a simple `if cost > limit` — no judgment involved |
| 4 | Response wording / tone | **A** | open-ended generation; there's no single "correct" wording to hardcode |
| 5 | Schema validation of tool args | **D** | correctness, not judgment; Pydantic/strict schema enforces it predictably |
| 6 | Retry decision | **D** | a policy (retry transient, fast-fail permanent) — deterministic classification, not opinion |
| 7 | Summary generation | **A** | condensing free text into an answer needs judgment |
| 8 | Escalation routing (low-confidence → human) | **D** | a threshold rule on a confidence/score is deterministic; *the human step itself* is HITL (W17). (Deciding *what counts as* low confidence with an LLM would be a defensible edge case — accept a well-argued **A** here.) |

**Grading (out of 8):** 1 point per row for the correct letter **with a sound reason**. A
correct letter with a hand-wavy or wrong reason scores 0 — the point is *why*. Item 8 is
the one legitimately arguable row (accept either with a strong justification).

Common confusions:
- **Tool selection marked D.** Tempting ("just match keywords"), but real questions are
  ambiguous — brittle rules break; this is where agentic earns its cost.
- **PII / cost / schema marked A.** The classic wrong default. These must be *enforced*,
  and an LLM enforces nothing reliably.
- **Retry marked A.** Retry is a *policy* keyed on the error type — deterministic.

## Part 2 — Wrong-default failures (model answers)

Strong examples for the deterministic concerns:
- **PII as agentic:** "an LLM told to redact PII will occasionally miss an email or a
  phone number → that record leaks downstream — a compliance breach, not a bug you can
  ship past."
- **Cost cap as agentic:** "an LLM deciding whether it's spent too much has no reliable
  notion of the running total → a runaway loop keeps calling and the bill balloons."
- **Schema validation as agentic:** "an LLM 'checking' arguments will pass malformed ones
  sometimes → a downstream tool crashes or does the wrong thing."

Full marks name a **concrete failure and its consequence**, not just "it might be wrong."

## Part 3 — Capstone decision (holistic rubric)

No single right answer — grade the **reasoning against the rule**. A strong submission:
- names a specific concern in *their* capstone,
- states whether it needs **enforcement** (→ deterministic) or **judgment** (→ agentic),
- picks the node type and gives **one** deciding reason,
- (bonus) notes what would go wrong with the other choice.

| Band | What it looks like |
|---|---|
| **Strong** | Correct table with sound reasons; two concrete wrong-default failures; a capstone concern decided on the enforce-vs-judge test |
| **Adequate** | Mostly correct table; reasons thin; capstone call reasonable but lightly argued |
| **Needs work** | Letters without reasons; PII/cost/schema marked agentic; "it depends" with no decision — assign a 1:1 |

## The teaching point

The lab wraps an **agentic core** (`think`) in **deterministic guardrails** (`pii_check`,
`cost_limit`). This drill is the reasoning behind that architecture. A learner who
internalises *"if a rule can enforce it, make it deterministic"* has the single most
production-valuable habit from W16 — and it's exactly what a strong DR #3 defense sounds
like.
