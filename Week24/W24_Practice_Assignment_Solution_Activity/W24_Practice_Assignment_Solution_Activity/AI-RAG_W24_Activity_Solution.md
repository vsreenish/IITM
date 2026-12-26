# AI-RAG · Week 24 — Activity Solution (Facilitator)

> Answer key for the integration-decision drill. Grade the **reasoning** — the goal is *measure,
> then decide; MCP for tools others would use; don't build MCP to build MCP.*

## Part 1 — Server design review (answer key)

| # | Tool | Behind MCP? | Why |
|---|---|---|---|
| 1 | `document_retrieval` (RAG) | **Yes** | reusable + RAG-heavy — overhead is negligible relative to the work; a tool others would use |
| 2 | `add(a,b)` trivial helper | **No** | trivial, single-app, no reuse — overhead dominates; direct call is simpler |
| 3 | `github_search` | **Yes** | could serve other apps (reuse) + ecosystem-style — a shared capability |
| 4 | `format_internal` one-off | **No** | bespoke, single-app, no reuse — keep it direct |

**The `divide` bug fix:** the tool should **catch the exception and return a JSON-RPC error**
(e.g., `{"error": {"message": "division by zero"}}`) — the server's `try/except` around the tool
call means one bad call returns an error result, **not a crashed process**. (Never let a tool take
down the server.)

**Grading (Part 1, 5 pts):** 1 pt per row for the right call *with a sound reason* + 1 pt for the
`divide` fix (return an error, don't crash). Reasons matter more than the label; **#2 and #4 must
be "no"** (bespoke/trivial), **#1/#3 "yes"** (reuse/heavy).

## Part 2 — Benchmark reading (model answers)

**(a)** The absolute overhead is **constant** (it's the pipe I/O + serialization, ~a fraction of a
ms). As a **percentage of the call**, it's tiny when the tool does real work (`document_retrieval`
spends ~42ms retrieving → 0.2ms is ~0.5%) and huge when the tool is trivial (`add` runs in
~0.01ms → 0.04ms overhead is ~80%). **Same overhead, different denominator.**
**(b)** `document_retrieval` is a **good** MCP candidate on latency grounds (overhead is noise
against its work); `add` is a **poor** one (the overhead is most of the call). Combined with
reuse, `document_retrieval` → MCP, `add` → direct.
**(c)** **No — MCP does not change output quality.** MCP changes the **transport** (how the tool is
called), not the tool's algorithm. Same retrieval, same result; only latency changes.

**Grading (Part 2, 3 pts):** 1 pt the constant-overhead / different-denominator explanation · 1 pt
the two latency verdicts · 1 pt "MCP changes transport, not quality."

## Part 3 — Capstone decision (holistic rubric)

No single right answer — grade against Part 1/2 logic + honesty. Strong submissions:
- correctly separate **MCP-worthy** (reuse/ecosystem/separation, ideally heavier tools) from
  **not** (bespoke/trivial/single-app),
- make a **Path A or Path B** decision backed by **a measured or projected number**,
- know a **justified skip is a full M5 pass**,
- name a concrete **revisit trigger** (e.g., "if a second app needs `document_retrieval`").

| Band | What it looks like |
|---|---|
| **Strong** | 4/4 design calls with reasons + the `divide` fix; correct percent-overhead explanation + quality answer; a capstone list + a Path A/B decision with a number + a revisit trigger |
| **Adequate** | Most calls right; benchmark mostly read correctly; decision present but thinly justified |
| **Needs work** | Puts trivial tools behind MCP "for consistency"; thinks MCP improves quality; "build MCP because it's cool" with no number — 1:1 before W25 |

## The teaching point

The lab is the M5 decision, defended at DR #5 (bar ≥ 3.0); this drill builds the reasoning. The
durable habits: **measure the overhead, then decide**; **MCP is cheap for heavy/reusable tools and
costly (relatively) for trivial ones**; **MCP changes the transport, not the quality**; and
**"don't build MCP to build MCP" — a justified skip, defended with numbers, is a full pass.**
