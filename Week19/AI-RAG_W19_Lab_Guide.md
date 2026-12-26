# AI-RAG · Week 19 Lab Guide (Notebooks + Design Lab)
## Multi-Agent Reality Check

W19 opens Phase 4 with **honesty**: most systems don't need multiple agents — *"one agent
with better tools"* wins more often than not. The two notebooks are now **hands-on sessions
(~60 min each)**: a short worked example, then a "Your turn" block where you build, run, and
reason. The design lab then applies it to **your own capstone** and produces the real
deliverable — an **honest, measured ADR path decision**. No API key; the notebooks only count
LLM calls.

---

# Part A — The notebooks (~60 min each, hands-on)

## How they work
Each notebook opens with a **worked example** you read and run (~10 min), then a **"Your turn"
block with four exercises** (~45–50 min). **Reference answers are included**, so the notebook
always runs green and doubles as the solution — but **try each exercise yourself first** (edit
the code, run your version, then compare).

```bash
jupyter lab            # or open the .ipynb in VS Code / Cursor
```
Pure Python — nothing to install. **Kernel → Restart & Run All** confirms everything runs;
then work the exercises.

## Notebook 1 — Measure the Multiplier (Day 1)
*Worked:* the 6 anti-patterns, then single-agent vs supervisor+2-workers on 5 tasks — **15 vs
36 calls, 2.4×**. *Your turn (4 exercises):*
1. **Add your own tasks** — see the multiplier hold; notice single-step tasks are the *worst*
   (overhead is a fixed tax).
2. **Build a 3-worker version** — predict first, then measure: more workers costs **more**, not
   less.
3. **Add a latency proxy** — count the agent-to-agent hand-offs the single agent doesn't have.
4. **Reason about break-even** — show that in a sequential model, multi-agent never wins on cost.

**Checkpoint ✅** — you've run your own tasks, seen "more workers = more cost," and can explain
where the extra calls (and round-trips) come from.

## Notebook 2 — One Agent with Better Tools + Decision Framework (Day 2)
*Worked:* the 3-agent Research+Writer+Editor design (12 calls) refactored to one agent + 4 tools
(5 calls, **58% fewer**); the 3-tier decision classifier. *Your turn (4 exercises):*
1. **Refactor a real 4-agent customer-support design** to one agent with tools — write both and
   measure (**16 → 4 calls, 75% fewer**).
2. **Extend the decision classifier** with your own rules and classify **5 scenarios from your
   own domain**.
3. **Place your own capstone** in a tier (this feeds your ADR — see Part B).
4. **Reflect** — honestly, what would you lose by *not* going multi-agent?

**Checkpoint ✅** — you can refactor a multi-agent design to one-agent-with-tools, extend the
tier helper, and place a new scenario correctly.

---

# Part B — The capstone design lab (the real deliverable) · ~2 hrs

The notebooks practised on generic examples; the lab is the same thinking applied to **your
capstone**, producing the committed docs. Notebook 2, Exercise 3 is your warm-up — expand it
here. Use the provided templates.

- **Step 1 — Design a hypothetical multi-agent breakdown** *(40 min)* → `docs/wk19-multi-agent-design.md`.
  A **supervisor + 2–3 workers** for your capstone: each agent's role, tools, prompt, and
  interactions. **Paper only.** Be honest about what each agent *adds* over a single agent.
  *(template: `MultiAgent_Design_Worksheet.md`)*
- **Step 2 — Refactor to single-agent with better tools** *(40 min)* → `docs/wk19-single-agent-refactor.md`.
  The tools **one** agent would need to do the same work (name, description, args) vs your current
  W18 agent. *(template: `SingleAgent_Refactor_Worksheet.md`)*
- **Step 3 — Cost + complexity comparison** *(20 min)* → `docs/wk19-comparison.md`.
  Expected LLM calls per query for **both** designs (use your W18 cost-per-call) + a complexity
  estimate. The notebooks gave you the method — now do it for your capstone.
  *(template: `Cost_Complexity_Comparison.md`)*
- **Step 4 — Pick your W20–22 path + ADR** *(20 min)* → append to `docs/adr/0001-capstone-framing.md`.
  **Multi-agent path** (explore W20–22 + build a small multi-agent) **OR** **single-agent path**
  (deepen tools + reliability). **Both are valid M4 deliverables.** Justify with your *measured*
  numbers. *(template: `ADR_Path_Decision.md`)*
- **Step 5 (Stretch, optional)** *(30 min)* — read one real multi-agent case study (Anthropic's
  research-agent post, CrewAI, AutoGen). Did multi-agent buy them something one agent + better
  tools couldn't? Note it in `docs/wk19-stretch.md`.

## The M4 path choice
This commits you for W20–22 (switchable but painful):
- **Single-agent path** — deepen tools + reliability. A **"justified single agent" is a passing
  M4.**
- **Multi-agent path** — explore architectures and build a small multi-agent.

Don't build multi-agent just to look advanced — that's anti-pattern #6.

## Done when…
- [ ] Both notebooks: **Restart & Run All** → green, and you've worked all 4 exercises in each.
- [ ] `docs/wk19-multi-agent-design.md`, `wk19-single-agent-refactor.md`, `wk19-comparison.md`
      committed.
- [ ] ADR updated with your W20–22 path + **measured** justification.
- [ ] The phrase **"one agent with better tools"** appears in your ADR.

## The mantra
**"One agent with better tools."** For any multi-agent design, ask *"could a single agent with
the right tools do this?"* — almost always, yes. Reach for multi-agent only when the work is
genuinely parallel/autonomous. Next: **W20 — Multi-Agent Architectures** (for when you *do*).
