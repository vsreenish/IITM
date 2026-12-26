# AI-RAG · Week 22 Lab Guide (Notebooks + M4 Milestone)
## Multi-Agent Debugging Lab [M4 + Design Review #4]

W22 closes Phase 4 with the **M4 milestone**. The two notebooks give you the debugging
superpowers (tracing, record/replay, cost diagnosis, load testing, the debug workflow); the
lab **consolidates your capstone** and prepares **DR #4**. Both paths from W19 are valid M4
work — multi-agent extension **or** justified single-agent alternative. Notebooks are offline
(pure stdlib); the load test runs real **Locust** against your capstone.

---

# Part A — The notebooks (~60 min each, hands-on)

Each: a worked example (~10 min), then "Your turn" (~50 min). References included so it runs
green — **try each yourself first.** Pure stdlib — nothing to install.

```bash
jupyter lab
```

## Notebook 1 — Tracing, Record/Replay & Cost Diagnosis (Day 1)
*Worked:* a JSON-lines **trace** across agents; reading it to find the **failure stage**;
**record → replay** (record decisions, replay them). *Your turn (4 exercises):*
1. **Find the failure stage** in an out-of-corpus run (the cascade origin).
2. **Inject a bug into a recording and replay** — make a flaky failure deterministic + localize it.
3. **Diagnose cost by (agent, tool)** — top driver + a remediation (max-iter / budget / cap).
4. **(Stretch) Structural-equivalence regression** — "same tools, same order?"

**Checkpoint ✅** — you can trace a multi-agent run, reproduce a bug by replay, and find cost
outliers.

## Notebook 2 — Load Testing & the Debug Workflow (Day 2)
*Worked:* the real `locustfile.py` (you run it against your capstone) + an in-notebook **load
simulation** (concurrency → p50/p95/p99 + error rate). *Your turn (4 exercises):*
1. **Find the saturation knee** — where errors jump / p99 climbs (nonlinear).
2. **Tokens → cost** — cost/request + "what would 10k/day cost?"
3. **Walk one failure** through **reproduce → trace → isolate → fix → verify** (a validation guard).
4. **Failure taxonomy review #2** — classify Phase-4 failures into the W14 5 categories.

**Checkpoint ✅** — you can load-test, run the 5-step debug workflow, and classify failures at
distributed scale.

---

# Part B — M4 consolidation + DR #4 prep (the lab) · ~3.5 hrs

**All five deliverables are required Core** (both paths produce the same set). If any is
missing, schedule a 1:1 before W23.

- **Step 1 — M4 deliverable consolidation** *(75 min)* — based on your W19 path:
  **Multi-agent:** production-ready supervisor + workers + coordination defenses (W21) + injection
  defenses (W18). **Single-agent:** justified single-agent + 2–3 better tools + documented
  reasoning. **Both:** the artifact passes `pytest eval/`; all **8 KPIs** reportable in
  `docs/kpi/wk22-snapshot.md`.
- **Step 2 — Basic load test with Locust** *(45 min)* — write `locustfile.py` for your capstone;
  hit `/ask` with **5 sample questions, 5 concurrent users, 60 seconds**. Record requests/sec,
  **p50/p95/p99**, error rate → `docs/wk22-load-test.md` **with interpretation** ("where would it
  break at 50 users? 200?"). *(Notebook 2 gives you the metrics + the knee method.)*
- **Step 3 — Failure taxonomy review #2** *(45 min)* → `docs/wk22-taxonomy-review.md` — categorize
  **every** failure mode you've defended W14–W22 into the 5 categories; for each: **defenses +
  tested-where**. DR #4 review material. *(template: `Taxonomy_Review_2_Template.md` if provided;
  else the notebook's `classify_w14` shape.)*
- **Step 4 — ADR v4 + KPI trajectory** *(30 min)* → update `docs/adr/0001-capstone-framing.md` to
  **v4 (M4)**: chosen architecture, coordination patterns (if multi), **Locust summary**,
  failure-defenses map, all **8 KPIs M3→M4** trajectory. Mark "v4 (M4) — Defended at DR #4."
- **Step 5 — DR #4 1-pager** *(45 min)* → `docs/dr/dr4-summary.md` (or 5 slides): (a) the
  **multi-agent decision** (chose / didn't) with measured W19–22 rationale, (b) architecture
  diagram (LangGraph `.mermaid`), (c) failure-defenses map, (d) **load-test result + capacity**,
  (e) **8-KPI trajectory M2→M3→M4**. **Peer dry-run.** *(template: `DR4_OnePager_Template.md`.)*

## DR #4 — the design review (separately scheduled, 15 min/learner)
`0:00–5:00` present · `5:00–10:00` two peers challenge · `10:00–13:00` instructor synthesis ·
`13:00–15:00` **ADR update committed live**. **Rubric focus: multi-agent decision defense.**
*(rubric: `DR4_Rubric.md`.)*

## The honest framing
- **Both paths are full M4 passes.** Single-agent learners **defend the decision** (the W19 cost
  numbers + W20 better-tools evidence) — *don't apologise for not building multi-agent; a
  measured choice is good engineering.*
- **Record-replay is the unlock** — without it, multi-agent debugging is essentially impossible
  (you can't reproduce). With it, you have a deterministic debugger.
- **Load testing is portfolio-grade** — "have you load tested?" now has a concrete answer.

## Done when…
- [ ] Both notebooks: **Restart & Run All** → green, all 4 exercises worked in each.
- [ ] M4 artifact passes `eval/`; `wk22-snapshot.md` (all 8 KPIs) committed.
- [ ] **Real Locust run** committed (`wk22-load-test.md`) with interpretation.
- [ ] Failure taxonomy review #2 documented (defenses-to-categories map).
- [ ] ADR v4 + DR #4 1-pager ready; peer dry-run done; **DR #4 held.**

Next: **Phase 5 (W23–W26) — MCP + Observability.** Phase 4 scaled *within* one app; Phase 5
integrates with the wider ecosystem and makes the capstone operable in the real world.
