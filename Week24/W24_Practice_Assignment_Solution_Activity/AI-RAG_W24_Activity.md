# AI-RAG · Week 24 — Activity: The Integration-Decision Drill

> **Mandatory hands-on · ~35–45 min.** W24 is about a **decision**, defended with numbers. In this
> drill you reason about server design, read a benchmark, and make (and justify) a build-or-skip
> call — the exact DR #5 skill. The habit: *MCP for tools you'd want others to use; measure before
> you decide; don't build MCP to build MCP.*

Reference: MCP **wins** for reused / ecosystem / separation-needed tools; **loses** for bespoke,
single-app, latency-sensitive tools. It adds a **small per-call latency** (transport, not
algorithm). The **percent-overhead** — small for heavy tools, large for trivial ones — is the real
driver.

---

## Part 1 — Design review a server

A learner's MCP server exposes these tools. For each, say whether it **belongs behind MCP** and
give a one-line reason.

| # | Tool | Behind MCP? | Why (one line) |
|---|---|---|---|
| 1 | `document_retrieval(query)` — wraps the RAG pipeline | | |
| 2 | `add(a, b)` — a trivial arithmetic helper used only here | | |
| 3 | `github_search(repo, query)` — could serve other apps too | | |
| 4 | `format_internal(obj)` — a one-off formatter for this UI | | |

Also spot one **design bug**: the server's `divide(a, b)` tool crashes the whole process on
`b=0`. What should it do instead?

## Part 2 — Read the benchmark + decide

A benchmark (N=20) returns:

| Tool | MCP mean | direct mean | overhead | overhead % |
|---|---|---|---|---|
| `document_retrieval` | 42.3 ms | 42.1 ms | 0.2 ms | 0.5% |
| `add` | 0.05 ms | 0.01 ms | 0.04 ms | 80% |

**(a)** Why is the *same* absolute overhead (~0.04–0.2 ms) **0.5%** for one tool and **80%** for
the other?
**(b)** Which tool is a good MCP candidate on *latency* grounds, and which isn't — and why?
**(c)** Does MCP change these tools' **output quality**? Why or why not?

## Part 3 — Your M5 decision

**(a)** For **your** capstone, list which tools are MCP-worthy (reuse / ecosystem / separation)
and which aren't.
**(b)** Write your **Path A or Path B** decision + the **one measured/projected number** behind it
+ a one-line justification. (A justified skip is a full M5 pass.)
**(c)** **When would you revisit** this decision?

---

## What to submit
1. The **4-row server design table** + the `divide` fix (Part 1).
2. Your **benchmark reading** — the percent-overhead explanation + latency verdicts + the quality
   answer (Part 2).
3. Your **capstone MCP-worthy list + Path A/B decision + when-I'd-revisit** (Part 3).

## Done when…
- [ ] All 4 tools classified (behind-MCP or not) with reasons + the `divide` fix.
- [ ] You can explain why the same overhead is 0.5% vs 80%, and that MCP doesn't change quality.
- [ ] Your capstone list + a Path A/B decision with a number + a revisit trigger.

*Why this matters:* the lab is your M5 build-or-skip decision, defended at DR #5 (bar ≥ 3.0). This
drill is the reasoning behind it — **measure, then decide; MCP for tools others would use.**
Notebook 2's benchmark + fit table let you confirm your answers with real numbers.
