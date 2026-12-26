# AI-RAG · Week 23 Lab Guide (Notebooks + MCP Exploration)
## MCP Fundamentals

W23 opens Phase 5 with the same honesty as W19: **MCP is an option, not the answer.** The two
notebooks make MCP concrete (build a miniature one, watch it talk) and teach the **one security
trap** (a poisoned tool description). The lab is **exploratory** — connect your capstone agent to
existing MCP servers and decide whether MCP earns a place. The notebooks are **fully offline**
(pure stdlib, no SDK/Node/key); the lab uses **real** MCP servers.

---

# Part A — The notebooks (~60 min each, hands-on)

Each: a worked example (~10 min), then "Your turn" (~50 min). References included so it runs
green — **try each yourself first.** Pure stdlib — nothing to install.

```bash
jupyter lab
```

## Notebook 1 — MCP, From the Wire Up (Day 1)
*Worked:* build a **minimal MCP server + client** and print the **three messages** (`initialize`
→ `tools/list` → `tools/call`); then the **real stdio transport** (the server as a separate
process). *Your turn (4 exercises):*
1. **Add a `word_count` tool** to the server (advertise + handle + call).
2. **Wire MCP into a mini agent** — list tools, pick one, call it.
3. **Handle errors on the wire** — unknown tool → a JSON-RPC error the client detects.
4. **(Stretch) The real MCP SDK (v2)** shape — read-only; the *same three steps*.

**Checkpoint ✅** — you can build/extend an MCP server, call it from an agent, and explain that
MCP is W13 tool-calling with a standard plug.

## Notebook 2 — When (Not) to Use MCP + Security (Day 2)
*Worked:* the **tool-poisoning demo** — a poisoned tool *description* hijacks an undefended agent
(**W18 injection via MCP**), and the defense. *Your turn (4 exercises):*
1. **Spot the poison** — find the hidden instruction in a tool description (which W18 category?).
2. **Implement the defense** — sanitize descriptions (treat as untrusted).
3. **The MCP value-add map** — classify tools MCP-helps / neutral / hurts.
4. **Your preliminary MCP decision** — build vs justified skip.

**Checkpoint ✅** — you recognise tool poisoning as W18 injection, can defend it, and can judge
when MCP helps vs over-engineers.

---

# Part B — The MCP exploration lab · ~2 hrs (Core) + ~30 min (Stretch)

Exploratory — connect to **existing** servers (someone else already wrote them) and document the
decision. **Node.js required** for many official servers (`npx`-installed).

- **Step 1 — Connect to the filesystem MCP server** *(45 min)* — install the official server
  (`npx @modelcontextprotocol/server-filesystem`); connect your capstone agent via **stdio**; call
  `list_directory` on your `data/` folder and `read_file` on a sample. Verify the tools work from
  inside your agent loop. Save `src/mcp/filesystem_client.py`.
- **Step 2 — Connect one other server** *(45 min)* — pick one that fits your capstone (**GitHub /
  Slack / sqlite / postgres / brave-search**); connect + call 1–2 tools end-to-end. If none fit,
  repeat Step 1 with a different folder/setup. Save `src/mcp/[name]_client.py`.
- **Step 3 — The MCP value-add map** *(45 min)* → `docs/wk23-mcp-value-map.md`. For **each**
  capstone tool in `src/agents/`, ask: reused across apps? ecosystem connector already exists?
  clear separation needed? Mark it **MCP-helps / MCP-neutral / MCP-hurts**. End with a W24
  recommendation: **build a custom MCP server, or skip MCP** — both are valid for M5.
  *(Notebook 2's value-add map gives you the shape.)*
- **Step 4 — ADR preliminary decision** *(15 min)* → update `docs/adr/0001-capstone-framing.md`
  with a **preliminary** MCP decision (locked in W24): *"we WILL / WILL NOT build a custom MCP
  server because [reason from the value-map]."*
- **Step 5 (Stretch, optional)** *(30 min)* — connect a **third** server (sqlite / postgres /
  brave-search / puppeteer). Note in `docs/wk23-stretch.md` — easier or harder than the first two?

## The honest rules
- **MCP is an option, not the answer.** Existing servers are the easy win; use them before
  building. Bespoke single-app tools → direct tool-calling (W13) is simpler.
- **Don't put every tool behind MCP** — mixed is normal (MCP for reuse/ecosystem; direct for
  bespoke).
- **MCP is not a security boundary.** Tool descriptions + outputs are untrusted (W18); wrap the
  setup in OS-level constraints. Deep compliance → W28.

## Done when…
- [ ] Both notebooks: **Restart & Run All** → green, all 4 exercises worked in each.
- [ ] `src/mcp/filesystem_client.py` + one other client committed; agent calls their tools.
- [ ] `docs/wk23-mcp-value-map.md` — per-tool MCP-helps/neutral/hurts.
- [ ] ADR updated with the preliminary MCP decision.

Next: **W24 — Build an MCP Server + Client (Milestone M5)** — build your own server exposing 3–4
tools, and lock the decision.
