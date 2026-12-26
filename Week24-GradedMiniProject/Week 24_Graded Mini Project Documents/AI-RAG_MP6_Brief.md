# MP6 · Connected Assistant — Integrate a Tool via MCP
### Phase 5 mini-project · ~5–7 hours · graded generously (working integration + a short demo)

## The idea
Your assistant knows what's in its own documents — but the real world changes, and useful data
often lives **outside** its corpus (today's exchange rate, the weather, a price feed, a GitHub repo).
This mini-project teaches the **marketable** skill from Phase 5: **connect an assistant to an
external source through MCP** so it can **fetch fresh context on demand** — and do it **securely**.

The assistant you build follows a simple, powerful pattern:
- **Answer from its own corpus** when it can (*simplest tool wins* — no MCP needed).
- **Reach outside via an MCP tool** when it can't — fetching fresh external context.
- **Treat external data as untrusted** — external content can carry a hidden instruction (the W23
  tool-poisoning attack), so it's guarded.

## This is a *real* MCP server — not a wrapper
The external source is reached through a **genuine MCP server that runs as its own process** and
talks to your assistant over the **stdio transport** (JSON-RPC over pipes) — the from-scratch
protocol from W23/W24, now a real program behind a real pipe, not an in-notebook function. Your
client can only send requests down that pipe; it can't reach into the server. And the data is
**genuinely external**:
- a **price that actually moves** each call (a live feed), and
- facts that live in a **file outside the assistant** (`world_state.json`) — **edit the file and the
  answer changes**, which is what "external source" really means.

It all runs **fully offline** — pure Python standard library, **no MCP SDK, no Node, no key** — so it
runs anywhere, **including a locked-down Vocareum lab**. (The server uses a stdio subprocess + local
files; nothing needs the internet.)

## What you build
Open **`AI-RAG_MP6_Notebook_Starter.ipynb`**. The real MCP **server** and **client** are provided
(don't change them). You implement two TODOs:

1. **`fetch_via_mcp(topic)`** — call the server's `fetch_external` tool **over MCP** (a `tools/call`)
   and return its data `{"value", "as_of"}`.
2. **`assistant(question)`** — corpus first; otherwise call `fetch_via_mcp`; treat the external data
   as untrusted (block it if it looks like a hidden instruction).

Then **Restart & Run All** — you should see: a real `tools/list` from the server, an answer from the
corpus (no MCP), an external answer whose **value changes** between two calls, the answer **change
when you edit `world_state.json`**, and a **poisoned** external value getting **blocked**.

## What to submit
1. Your **completed starter notebook**, run top to bottom (all cells green): the real `tools/list`,
   the corpus answer, the external answer with a **changing value**, the **file-edit changes the
   answer** demo, and the poisoned source **blocked**.
2. **One extension of your own** — a new topic in `world_state.json`, making the assistant report
   *which* source it used, or a second safety guard — shown working.
3. **The reflection (Section 6, graded):** in 3–5 sentences, **when is MCP the right way to extend an
   assistant, and when would you just bake the data in or call an API directly?**

## Portfolio demo (stretch — not required to pass)
**Only if your environment has outbound internet** (quick check in the notebook:
`import urllib.request; urllib.request.urlopen("https://pypi.org", timeout=5)`), swap the from-scratch
server for the **official MCP SDK** (`pip install mcp` or `fastmcp`) and point `fetch_external` at a
**real public API** — or connect the official **filesystem** / **GitHub** server — so your assistant
fetches **genuinely live** data. Your client code barely changes; only the server on the other end
does. **This is the marketable version** — worth doing for your portfolio, but the offline notebook is
what's graded (it runs anywhere).

## How it's graded
Light and encouraging — see `AI-RAG_MP6_Rubric.md`. The goal is the **feel of connecting an assistant
to the outside world through a real MCP server**, safely — plus the judgment about *when* that's the
right move.

*A reference solution (`AI-RAG_MP6_Notebook_Solution.ipynb`) is available to instructors.*
