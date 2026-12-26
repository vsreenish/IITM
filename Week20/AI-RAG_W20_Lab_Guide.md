# AI-RAG · Week 20 Lab Guide (Notebooks + Path-Forked Lab)
## Multi-Agent Architectures

W20 **path-forks** (from your W19 choice): the **multi-agent path** builds a supervisor-worker;
the **single-agent path** builds 2–3 better tools. **Both are valid M4 work, and both are real
effort.** The two notebooks are hands-on sessions (~60 min each): a short worked example, then a
"Your turn" block. NB1 is shared (patterns + role design); NB2 is forked (Track A / Track B).
Offline; no key.

---

# Part A — The notebooks (~60 min each, hands-on)

Each notebook: a worked example (~10 min), then "Your turn" (~45–50 min). Reference answers are
included so it runs green — **try each yourself first.**

```bash
jupyter lab            # NB1 is pure Python; NB2 installs LangGraph + pydantic in its setup cell
```

## Notebook 1 — Patterns + Role Design (Day 1, shared — both paths)
*Worked:* the 6-architecture catalogue + `suggest_pattern`; **role design** via two checkers
(`role_bleed`, `coverage_gap`) on a BAD vs GOOD tool map. *Your turn (4 exercises):*
1. **Classify patterns** — run `suggest_pattern` on 5 of your own scenarios; note where you'd
   override it.
2. **Fix a broken role design** — edit a 3-agent map until role bleed *and* coverage gap are both
   empty.
3. **Check your own capstone** — define your agents' tool sets; run the checkers.
4. **Roles as contracts** — write each agent's owns / doesn't / hands-off (feeds your ADR).

**Checkpoint ✅** — you can place a problem on the catalogue and fix role bleed / coverage gaps
from a tool map. *(Tool partitioning matters for the single-agent path too.)*

## Notebook 2 — Build It (Day 2, **path-forked**)
*Worked:* a supervisor + 2 worker **subgraphs** (a graph as a node), the trace, and
`draw_mermaid(xray)`; plus a **better-tool** pattern (a Pydantic structured-output tool). *Your
turn — do your track:*
- **🅰 Multi-agent:** **A1** add a 3rd worker subgraph (fact-check) and re-wire the supervisor;
  **A2** measure the cost multiplier vs a single agent (the W19 reality check on your build).
- **🅱 Single-agent:** **B1** build a `MeetingRequest` structured-output tool; **B2** build a
  multi-corpus `retrieve(query, corpus)` tool.
- **Both:** run on 3 questions and reflect — did it beat your W18 baseline? (If multi-agent
  didn't pay off, the W19 "revert" rule applies.)

**Checkpoint ✅** — Track A: a working supervisor-worker from subgraphs + a measured multiplier.
Track B: 2 new tools with proper schemas, tested.

---

# Part B — The path-forked lab (M4 work) · ~2.5 hrs

- **Step 1 — Build for your path** *(60 min)* —
  **Multi-agent:** `src/agents/multi_agent.py` — supervisor + 2–3 workers as LangGraph
  **subgraphs**; each agent a distinct role + tool partition + system prompt.
  **Single-agent:** `src/agents/better_tools.py` — add 2–3 new tools to your W17 agent, each with
  a Pydantic schema, a clear description, and edge cases.
  *(templates: `Role_Partition_Worksheet.md` for the multi-agent path.)*
- **Step 2 — Run the full golden set (20 Qs)** *(60 min)* — save to `results.db` with
  `path='multi_agent'` or `path='better_tools_single_agent'`. Eyeball quality vs your W18 baseline.
- **Step 3 — KPI snapshot + cost comparison** *(45 min)* → `docs/kpi/wk20-snapshot.md` — all 8
  KPIs vs M3 (wk18). **Multi-agent: expect cost UP and latency UP; quality may or may not
  improve.** Single-agent: cost similar, quality up if the tools help. Honest commentary.
  *(template: `KPI_Comparison_M3_to_W20.md`.)*
- **Step 4 — ADR update** *(15 min)* → `docs/adr/0001-capstone-framing.md`: the chosen
  architecture, role assignments + tool partitioning (if multi), reasoning grounded in your W20
  numbers.
- **Step 5 (Stretch, optional)** *(30 min)* — try the *other* path briefly (one better tool if you
  went multi-agent; sketch a 2-worker version if you went single-agent). Note it in
  `docs/wk20-stretch.md`.

## The honest rules (from W19, still in force)
- **No multi-agent for its own sake.** If your multi-agent system underperforms your single-agent
  baseline, consider **reverting** — "one agent with better tools" still applies.
- **Single-agent path is not less effort.** Building 2–3 high-quality tools (schemas,
  descriptions, edge cases) is comparable work to a multi-agent build.
- **Role design > orchestration.** Most multi-agent failures come from bad role boundaries, not
  bad routing.

## Done when…
- [ ] Both notebooks: **Restart & Run All** → green, and you've worked your track's exercises.
- [ ] `multi_agent.py` **OR** `better_tools.py` committed and run on the 20-question golden set.
- [ ] `wk20-snapshot.md` (all 8 KPIs vs M3) + honest commentary.
- [ ] ADR updated with the architecture + reasoning grounded in your numbers.

Next: **W21 — Coordination + Communication** — shared state vs message passing, delegation +
aggregation, and the coordination failures (deadlock, cascade, circular delegation) that only
exist once you have multiple agents.
