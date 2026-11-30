# AI-RAG · Week 16 — Activity: The Deterministic-vs-Agentic Drill

> **Mandatory hands-on · ~30–40 min.** The W16 production discipline in practice.
> For each concern in a real agent, decide whether it should be a **deterministic**
> node (hardcoded Python — predictable, testable, cheap) or an **agentic** node (an LLM
> decides — for genuine judgment), and **justify it in one line**. The habit this builds:
> *default to deterministic; reach for agentic only where judgment is genuinely needed.*

The rule of thumb: if a concern has a **correct answer a rule can enforce** (validation,
redaction, limits, policy), it's **deterministic**. If it needs **open-ended judgment**
about ambiguous input (what to say, which tool fits), it's **agentic**. A wrong default —
an agentic node doing something that must be enforced — fails *sometimes*, and "sometimes"
can be a breach or a runaway bill.

---

## Part 1 — Classify eight concerns

For each, mark **D** (deterministic) or **A** (agentic) and give a one-line why. This is
your submission.

| # | Concern | D / A | Why (one line) |
|---|---|---|---|
| 1 | **PII scrubbing** of the user's input before any LLM call | | |
| 2 | **Tool selection** — which of the four tools to call | | |
| 3 | **Cost cap** — stop if cumulative cost exceeds a threshold | | |
| 4 | **Response wording / tone** of the final answer | | |
| 5 | **Schema validation** of a tool's arguments | | |
| 6 | **Retry decision** — retry a failed tool call or not | | |
| 7 | **Summary generation** — condense retrieved chunks into an answer | | |
| 8 | **Escalation routing** — send low-confidence cases to a human | | |

## Part 2 — Spot the wrong default

For **two** of the concerns you marked **deterministic**, write one sentence describing
what would go wrong if you (mistakenly) made it an **agentic** node instead. Be concrete
(e.g. "an LLM asked to redact PII will occasionally miss an email → a data leak").

## Part 3 — Apply it to your capstone

Name **one** concern in *your* capstone agent that you were treating as agentic (or hadn't
decided), and argue whether it should be deterministic instead. State the node type you'll
use and the one reason that decides it.

---

## What to submit

1. The completed **eight-row table** (Part 1) — D/A + a one-line why each.
2. Your **two wrong-default** descriptions (Part 2).
3. Your **capstone decision** (Part 3).

## Done when…

- [ ] All eight concerns classified with a defensible one-line reason.
- [ ] Two wrong-default failure modes described concretely.
- [ ] One capstone concern decided, with the node type and the deciding reason.

*Why this matters:* in the lab you add two **deterministic** guardrail nodes (PII, cost)
around your **agentic** core (think). This drill is the reasoning behind that shape — and
"default to deterministic" is the single most production-valuable habit from W16.
