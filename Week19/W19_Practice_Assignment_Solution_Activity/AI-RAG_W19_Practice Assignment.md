# AI-RAG · Week 19 — Activity: The Refactor Drill

> **Mandatory hands-on · ~30–40 min.** The reality check in practice. Take a multi-agent
> design, **refactor it into one agent with better tools**, and **classify** several tasks
> into the decision-framework tiers. The habit this builds: *for any multi-agent design, ask
> "could one agent with the right tools do this?" — almost always, yes.*

The 3-tier decision framework: **Tier 1** (sequential + bounded → one agent + better tools) ·
**Tier 2** (independent parallel streams → one agent that fans out) · **Tier 3** (genuinely
autonomous, persistent, role-specialised → multi-agent). Most work is Tier 1.

---

## Part 1 — Refactor a multi-agent design

Here is a proposed multi-agent system for a **customer-support assistant**:

- **Supervisor agent** — routes the request
- **Lookup agent** — searches the knowledge base
- **Account agent** — checks the customer's account/orders
- **Reply agent** — writes the final response

**Refactor it to a single agent.** List the **tools** one agent would need to do the same
work (name + one-line description), and note what you *removed* (agents / hand-offs).

| Single-agent tool | Description |
|---|---|
| | |
| | |
| | |
| | |

**Removed:** <which agents/hand-offs disappear, and why that's simpler>

## Part 2 — Classify seven tasks into tiers

For each, mark **Tier 1 / 2 / 3** and give a one-line why.

| # | Task | Tier | Why (one line) |
|---|---|---|---|
| 1 | Answer HR questions from the policy docs, step by step | | |
| 2 | Generate 3 marketing taglines in parallel, then pick the best | | |
| 3 | A research bot that crawls sources all day on its own | | |
| 4 | Look up an order status and explain the refund policy | | |
| 5 | Draft a report: research, write, then edit it | | |
| 6 | Two independent teams each own a billing bot and a support bot | | |
| 7 | Summarise a document and email the summary | | |

## Part 3 — Apply it to your capstone

In one or two sentences: is your capstone **Tier 1, 2, or 3**? What's the **one reason** — and
if you were tempted by multi-agent, what tool(s) would let a single agent do the same work?

---

## What to submit
1. The **single-agent tool list** (Part 1) + what you removed.
2. The completed **seven-row tier table** (Part 2).
3. Your **capstone tier** call (Part 3).

## Done when…
- [ ] The support design is refactored to a single agent with a clear tool list.
- [ ] All seven tasks are tiered with a defensible reason.
- [ ] Your capstone is placed in a tier, with the deciding reason.

*Why this matters:* the lab makes you design a multi-agent version of your capstone and refactor
it back. This drill is the reasoning behind that — and **"one agent with better tools"** is the
single most useful habit from W19. (Most of your answers will be Tier 1. That's the point.)
