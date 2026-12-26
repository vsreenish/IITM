# AI-RAG · Week 24 Lab Guide (Notebooks + M5 Milestone)
## Build an MCP Server + Client [M5 + Design Review #5]

W24 closes Phase 5 with the **M5 milestone**. The theory is small — the *doing* is the point, so
the **two notebooks are heavy** (a full build + a real measurement). The lab consolidates your
capstone into an **integration decision** (build MCP or a justified skip) and preps **DR #5**
(bar now **≥ 3.0**). Notebooks run **fully offline** (pure stdlib + pydantic — no MCP SDK, no
Node, no key); your real M5 build uses **FastMCP** (shown as reference).

---

# Part A — The notebooks (~75–90 min each, heavy)

Each: a worked build/measurement (~15 min), then **six** exercises (~60–75 min). References
included so it runs green — **try each yourself first.**

```bash
jupyter lab
```

## Notebook 1 — Build a Custom MCP Server (Day 1)
*Worked:* extend W23's minimal MCP into a **3-tool server** (`document_retrieval` / `fact_check`
/ `structured_extract`) with schemas + descriptions + **error handling**; connect the agent and
run a **mixed batch (2 MCP + 1 direct)** with a `[MCP]`/`[DIRECT]` trace; then the **real stdio
transport** (subprocess). *Your turn (6 exercises):*
1. **Add a 4th tool** (`summarize`).
2. **Errors over the wire** — unknown tool / bad args → JSON-RPC errors.
3. **Pydantic-validate a tool's output** — catch malformed results at the boundary.
4. **Register MCP tools into the agent registry** — called identically to direct tools.
5. **Handle a tool that raises** — server catches → error result, no crash.
6. **(Stretch) The real FastMCP server** — read-only; what does the SDK do for you?

**Checkpoint ✅** — you can build a custom MCP server with real tools, error handling, and output
validation, and connect it to an agent.

## Notebook 2 — The Trade-off, Measured (Day 2)
*Worked:* a **real benchmark** — MCP-routed (subprocess round-trip) vs direct in-process, N=20
(warmed up), mean/p50/p95 → actual overhead. *Your turn (6 exercises):*
1. **Benchmark all 3 tools** — per-tool overhead table.
2. **"Worth it?" per tool** — latency + reuse/ecosystem → keep-MCP / go-direct.
3. **The percent-overhead insight** — the same ~ms overhead is **~1% of a RAG call but ~100% of a
   trivial call** (the real decision driver).
4. **The tools-by-MCP-fit table** (DR #5 artifact).
5. **Your Path A or Path B M5 decision** with measured reasoning.
6. **"When I'd revisit"** + the M4→M5 KPI note.

**Checkpoint ✅** — you measured the MCP overhead, understand *why* it matters more for fast tools,
and have a data-backed M5 decision.

---

# Part B — M5 consolidation + DR #5 prep · ~3 hrs

**PATH-FORKED** — Path A (build MCP) OR Path B (justified skip). **Both produce the same 5
artifacts; both are full M5 passes.** Anyone missing one → 1:1 before W25.

- **Step 1 — M5 Path A or B** *(75 min)* —
  **Path A (build):** finalize `src/mcp_server/server.py` with **3–4 tools** (Pydantic schema,
  LLM-facing description, error handling); connect your agent; run **all 20 golden-set questions**
  through the MCP-routed version.
  **Path B (skip):** finalize `docs/wk24-justified-skip.md` (per-tool analysis + latency reasoning
  + decision criteria); run the 20 questions through your **direct** version as the M5 baseline.
- **Step 2 — Measured trade-off note** *(45 min)* → `docs/wk24-mcp-tradeoff.md`. Path A: measure
  MCP-routed vs direct latency (**N=20 each**; the Notebook 2 harness); document overhead. Path B:
  **project** what the overhead would be. Both: end with **"when I'd revisit."**
- **Step 3 — KPI snapshot** *(30 min)* → `docs/kpi/wk24-snapshot.md`. Path A: **latency up
  slightly** (MCP overhead), **quality flat** (transport, not algorithm). Path B: mirrors W23.
  Compare with M4 (wk22) — show the M4→M5 trajectory.
- **Step 4 — ADR v5 + Phase-5 closure** *(30 min)* → update `docs/adr/0001-capstone-framing.md`
  to **v5 (M5)**; **lock the MCP decision** + reasoning; note tools that DID (A) or WOULD (B)
  benefit. Mark "v5 (M5) — Defended at DR #5."
- **Step 5 — DR #5 1-pager** *(30 min)* → `docs/dr/dr5-summary.md`: (a) the MCP decision with
  measured reasoning, (b) the **tools-by-MCP-fit table**, (c) trade-off measurement (latency +
  complexity), (d) 8-KPI trajectory **M4 → M5**, (e) when you'd revisit. **Peer dry-run.**

## DR #5 — the design review (separately scheduled, 15 min/learner)
`0:00–5:00` present · `5:00–10:00` two peers challenge · `10:00–13:00` instructor synthesis ·
`13:00–15:00` **ADR update committed live**. **Rubric focus: integration-architecture defense.
Passing bar: average ≥ 3.0** (up from 2.5). *(rubric: `DR5_Rubric.md`.)*

## The honest rules
- **Don't build MCP to build MCP.** M5 expects an integration **decision** — build OR skip with
  measured reasoning both pass. Some of the best M5s are justified skips.
- **MCP changes the transport, not the algorithm** — don't expect a quality change; expect a
  little latency.
- **Overhead is relative** — cheap for heavy tools (RAG), costly for trivial ones. **"MCP for the
  tools you'd want others to use."**
- **stdio only** for the capstone (SSE/remote is production multi-client — deferred).

## Done when…
- [ ] Both notebooks: **Restart & Run All** → green; all 6 exercises worked in each.
- [ ] Path A: server + agent integration, 20 questions run. Path B: skip-justification, 20 run.
- [ ] `wk24-mcp-tradeoff.md` (measured or projected) + `wk24-snapshot.md` (M4→M5).
- [ ] ADR v5 + DR #5 1-pager; peer dry-run; **DR #5 held (avg ≥ 3.0).**

Next: **Phase 6 (W25–W27) — Production Readiness.** Observability → production eval → cost. The
capstone goes from *working* to *observable*.
