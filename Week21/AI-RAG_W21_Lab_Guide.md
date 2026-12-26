# AI-RAG · Week 21 Lab Guide (Notebooks + Coordination Lab)
## Coordination + Communication

W21 is the hardest *concepts* week — and its lesson is blunt: **failure injection is how you
learn it.** The two notebooks are hands-on-heavy (worked example + a large "Your turn" block).
NB1 is the mechanics (communication, delegation, aggregation); NB2 is the **failure-injection
lab** (break coordination on purpose, then defend it). Then the lab applies all of it to **your
capstone**. Everything is offline — pure LangGraph coordination mechanics, no LLM, no key.

---

# Part A — The notebooks (~60 min each, hands-on)

Each notebook: a worked example (~10 min), then "Your turn" (~50 min). Reference answers are
included so it runs green — **try each yourself first.** Both install LangGraph in the setup cell.

```bash
jupyter lab
```

## Notebook 1 — Communication, Delegation & Aggregation (Day 1)
*Worked:* shared-state vs message-passing + the decision rule; the **last-write-wins trap** and
its fix (reducer / namespace); **delegation + an aggregation node**. *Your turn (4 exercises):*
1. **Fix a last-write-wins bug** — 3 workers clobbering one key → all survive.
2. **A voting aggregator** — 3 verdicts → majority wins.
3. **A capability-based router** — match a task to an agent by capabilities (the A2A Agent-Card idea).
4. **(Stretch) An A2A-style Agent Card + handoff** — publish a card, discover + delegate.

**Checkpoint ✅** — you can prevent state corruption (reducer/namespace), aggregate by
concatenation *or* voting, and route by capability.

## Notebook 2 — The Failure-Injection Lab (Day 2)
*Worked:* inject + fix **deadlock** (bounded wait → timeout + abort; never actually hangs).
*Your turn — inject → observe → fix → verify:*
1. **Cascade** — worker A returns malformed output, B trusts it → wrong answer; fix: **validate
   before passing**.
2. **Circular delegation** — supervisor loops forever; `recursion_limit` catches it; fix:
   **max-depth guard** (stops gracefully).
3. **A distributed primitive** — a **lock** on a shared slot (stretch: upgrade to a **lease**).
4. **Mini-MAST classification** — bucket broken traces into the 3 MAST categories.

**Checkpoint ✅** — you injected and defended all three coordination failures, added a lock, and
classified failures with MAST.

---

# Part B — The coordination lab (on your capstone) · ~2.5 hrs

- **Step 1 — Inject + survive 3 coordination failures** *(60 min)* — on **your** capstone
  (multi-agent path) or your tool chain (single-agent path), inject **deadlock, cascade,
  circular delegation**. Verify each fails as expected, then apply the defenses (timeout+abort,
  output validation, max-depth). Re-run; verify each is blocked. Save **before/after traces** to
  `docs/wk21-failure-runs/`.
- **Step 2 — Apply one distributed primitive** *(60 min)* — pick **one** of lock / lease /
  consensus / arbitration and apply it where it adds value (e.g., a lock on the shared
  `final_answer` slot so two workers don't overwrite each other). Document the choice + reason in
  `docs/wk21-primitive.md`.
- **Step 3 — KPI snapshot + ADR** *(45 min)* → `docs/kpi/wk21-snapshot.md` (compare vs wk20).
  Coordination failures should **not** appear in normal runs — but the defenses are now in place
  if they happen. Update `docs/adr/0001-capstone-framing.md`: coordination patterns, the
  distributed primitive(s), and the failure-mode defenses (with your **explicit conflict-
  resolution rule**).
- **Step 4 — Update the defense map** *(15 min)* → `docs/wk21-defenses.md`:
  **failure-mode → defense → tested-where.** (This is W22 review material.)
- **Step 5 (Stretch, optional)** *(30 min)* — add a **second** primitive (e.g., a lease with a
  timeout after a lock). Test it; note in `docs/wk21-stretch.md`.

**Single-agent path:** tool-to-tool coordination has the same failure modes — **cascade
especially** (tool A's bad output feeds tool B). Apply the same defenses at smaller scale.

## The honest rules
- **Don't over-engineer locks** — sequential graphs need **zero**; most capstones need **0–2**
  primitives total. Reach for one only when parallel access can actually conflict. **App-scale,
  not infra-scale** — you're not running Kafka.
- **Conflict resolution must be explicit** — if two agents disagree, state the rule (vote /
  arbitration / priority) in the ADR; otherwise the system silently picks one.
- **The W14 framework still works** — cascade is the "silent" category at multi-agent scale.

## Done when…
- [ ] Both notebooks: **Restart & Run All** → green, and you've worked all 4 exercises in each.
- [ ] 3 failure injections + defenses on your capstone; before/after traces saved.
- [ ] One distributed primitive applied + documented.
- [ ] `wk21-snapshot.md` + ADR updated (coordination patterns, primitive, defenses, conflict rule).
- [ ] Defense map updated (failure-mode → defense → tested-where).

Next: **W22 — Multi-Agent Debugging Lab (Milestone M4 / DR #4)** — cross-agent tracing, replaying
non-deterministic bugs, cost-explosion diagnosis, and load testing.
