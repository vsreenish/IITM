# AI-RAG · Week 19 — Activity Solution (Facilitator)

> Answer key for the Refactor Drill. Grade the **reasoning**, not the letters — the goal is the
> habit *"for any multi-agent design, ask: could one agent with the right tools do this? — almost
> always, yes."*

Recall the 3-tier framework: **Tier 1** (sequential + bounded → one agent + better tools) ·
**Tier 2** (independent parallel streams → one agent that fans out) · **Tier 3** (genuinely
autonomous + role-specialised → multi-agent). The deciding factor for Tier 3 is **autonomy +
role-specialisation** — *not* mere persistence or parallelism (a long-running loop or a fan-out is
still one agent).

---

## Part 1 — Refactor the support design (answer key)

The proposed four agents collapse to **one agent + two tools**:

| Single-agent tool | Description |
|---|---|
| `search_kb` | Search the support knowledge base / policy docs for the answer |
| `get_account` | Look up the customer's account + order/refund status |

*(Accept 2–3 cleanly-scoped tools — e.g. splitting `get_account` and `get_order_status`. A bonus
`escalate_to_human` for cases the agent can't resolve is good support practice, not required.)*

**Removed — and why that's simpler:**
- **Supervisor agent** → gone. The agent loop **routes natively**: choosing which tool to call *is*
  the routing. A separate router agent re-does what tool-calling already does.
- **Reply agent** → gone. Writing the final response is the **LLM's own output** — not a tool and
  not an agent. Nobody needs to "own" replying.
- **All inter-agent hand-offs** → gone. One shared context, one loop — no serialising state between
  agents, nothing lost in translation between a Lookup agent and a Reply agent.

So **4 agents → 1 agent + 2 tools**: the two *doer* agents (Lookup, Account) become tools; the two
*coordination/output* agents (Supervisor, Reply) **vanish** because the loop and the LLM already do
that work.

**Grading (Part 1, out of 5):** 2 pts the two tools (Lookup + Account → tools) · 2 pts removing
**both** Supervisor (routing = the loop) **and** Reply (response = LLM output) *with the reason* ·
1 pt naming that the hand-offs disappear. *(Common miss: keeping a "reply tool" or a "router tool"
— that's the old agents wearing a tool costume.)*

## Part 2 — Tier the seven tasks (answer key)

| # | Task | Tier | Why (one line) |
|---|---|---|---|
| 1 | Answer HR questions from policy docs, step by step | **1** | Sequential + bounded: retrieve → answer. One agent + a search tool. |
| 2 | Generate 3 taglines in parallel, then pick the best | **2** | Parallel fan-out → **one** agent makes 3 calls and selects — not three agents. |
| 3 | A research bot that crawls sources all day on its own | **3** | Genuinely autonomous + **open-ended** (no bounded end state) — the real persistent case. |
| 4 | Look up an order status and explain the refund policy | **1** | Sequential + bounded: one lookup + one explanation. One agent, two tools. |
| 5 | Draft a report: research, write, then edit | **1** | *Looks* like 3 agents; it's sequential + bounded → one agent with tools. The classic refactor. |
| 6 | Two teams each own a billing bot and a support bot | **3** | Role-specialised across **ownership/deployment boundaries** — the organisational reason to split. |
| 7 | Summarise a document and email the summary | **1** | Sequential + bounded: summarise → send. One agent + an email tool. |

**Four of seven are Tier 1 — that's the point of the drill.**

**Grading (Part 2, out of 7):** 1 pt per row for the **tier + a sound reason**. The tier alone with
no reason scores 0; a defensible reason with a near-miss tier gets partial credit (see the two
judgement calls below).

**The two judgement calls (accept well-argued either way):**
- **#3** — the strongest answers notice that *persistence alone isn't the trigger* (per the corrected
  framing): one **persistent single agent** with tools can crawl all day, and it only becomes
  multi-agent if sub-roles genuinely diverge (crawler + summariser + critic running independently).
  Accept **Tier 3** (open-ended autonomy) **or** a reasoned "one persistent agent." Mark down only an
  unreasoned pick.
- **#6** — this is barely a "multi-agent system" at all: it's **two independent single agents** that
  happen to coexist, split for an *organisational* reason (different teams, different deploys), not a
  technical one. Full marks name that each bot is internally **Tier 1**.

**Common confusions:**
- Calling **#5 Tier 3** ("research/write/edit = 3 agents") — the headline W19 trap. It's Tier 1.
- Calling **#2 Tier 3** — fan-out is a single-agent pattern, not multi-agent.
- Over-tiering #1, #4, #7 — anything sequential and bounded is Tier 1, however many *steps* it has.

## Part 3 — Your capstone (holistic)

No single right answer — grade the reasoning. A strong submission:
- places the capstone in a **tier** with **one deciding reason** (for most learners: **Tier 1** —
  bounded + sequential),
- if they were tempted by multi-agent, names the **tool(s)** that let one agent do the same work
  (the Part 1 move applied to their own project),
- is honest about Tier 2/3 **only** when there's genuine parallelism or genuine open-ended autonomy /
  ownership boundaries — not just "it feels big."

| Band | What it looks like |
|---|---|
| **Strong** | Support design → 1 agent + 2 tools with Supervisor **and** Reply removed for the right reason; 7/7 tiers (4× Tier 1) with reasons, handles #3/#6 with nuance; capstone placed in a tier with the deciding reason + the tool(s) that replace any tempted agents |
| **Adequate** | Refactor mostly right but keeps a stray router/reply tool; 5–6 tiers right; capstone tiered but the "one reason" is thin |
| **Needs work** | Tools just rename the agents; miss the #5 trap or over-tier the bounded tasks; capstone defaults to multi-agent with no reason — revisit before the lab |

## The teaching point

The lab makes learners build a multi-agent version of their capstone and **refactor it back**. This
drill is the reasoning behind that. The durable habits: **routing is the agent loop, replying is the
LLM** (so those "agents" were never needed); **steps are not agents** (sequential + bounded = Tier 1,
no matter how many steps); and **multi-agent earns its place only for genuine autonomy + role-
specialisation or real ownership boundaries** — not persistence, not parallelism. When in doubt:
**one agent with better tools.** Most of the time, that's the answer.
