---
created: 2026-12-30
updated: 2026-12-30
---
# Multi-agent at a glance

One line for each concept from Weeks 19 to 22. A linked name has a full note.

## The reality check

| Concept | In one line | Week |
|---|---|---|
| Most systems do not need multi-agent | "One agent with better tools" wins more often than not. Multi-agent is a deliberate choice, not a default. | 19 |
| Six anti-patterns | Sequential workflows, single-source RAG, cost-sensitive use, latency-critical UX, strong consistency, and building it to look impressive. | 19 |
| The multiplier | The same 5 tasks took 15 LLM calls with one agent and 36 with a supervisor and 2 workers: 2.4 times the calls. Complexity grows too. | 19 |
| One agent with better tools | For any multi-agent design, ask first: could a single agent with the right tools do this? Three agents became one agent with 4 tools, with the same output and 58% fewer calls. | 19 |
| When multi-agent is justified | Genuinely independent parallel streams, different models per role, or organisational reasons (each team owns one agent). | 19 |
| Three tiers | **Tier 1**, sequential and bounded: one agent with better tools. Most capstones. **Tier 2**, independent parallel streams: one agent that fans out. **Tier 3**, autonomous, persistent, role-specialised: multi-agent. Rare. | 19 |
| The M4 choice | Build a small multi-agent system, or deepen the single agent. Both pass, if the choice is justified with measured numbers. | 19 |

## Architectures

| Concept | In one line | Week |
|---|---|---|
| The single-agent ceiling | The signal for multi-agent: the prompt grows so long the model forgets its own rules, and with more tools it starts picking the wrong ones. | 20 |
| The real cost | Anthropic's production number is 3 to 10 times the tokens of a single agent for an equivalent task. Assume multi-agent is expensive. | 20 |
| When it wins | The context exceeds one window, the task splits into independent parallel threads, or the task is valuable enough to justify the token bill. | 20 |
| Five building blocks | Prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer. Every architecture is made of these. | 20 |
| Supervisor-worker | A central agent receives every request, routes it to a worker and aggregates. Routing is its only job. The production default, and easy to trace. | 20 |
| Swarm | Peers hand off to each other directly, with no supervisor. Fewer hops, harder to trace. Move to it only when data shows latency is the bottleneck. | 20 |
| The other architectures | **Hierarchical:** supervisors of supervisors. **Planner-executor teams:** one plan, parallel executors. **Sequential pipeline:** a fixed order, often just a workflow. **Debate:** agents argue to a verdict, rarely production. | 20 |
| Roles are contracts | For each agent define what it owns, what it does not do, and how it hands off. One job per agent, with a short prompt and few tools. | 20 |
| Role bleed and coverage gap | **Role bleed:** two agents do the same work. **Coverage gap:** a needed step is nobody's job, so it silently does not happen. | 20 |
| Tool partitioning | One tool belongs to one agent. An agent that needs another's work delegates; it does not share the tool. | 20 |
| Subgraph | A graph used as a node. Each worker is its own small `StateGraph`, so it can be tested alone. `draw_mermaid(xray=True)` draws the full hierarchy. | 20 |
| Frameworks | **LangGraph:** explicit graph and state, the production default. **CrewAI:** role-based, fast to prototype, less control. **AutoGen:** conversational and debate. | 20 |
| The cost check | The build will show cost and latency going up. If quality did not improve, revert. | 20 |

## Coordination

| Concept | In one line | Week |
|---|---|---|
| Why it matters | About 79% of multi-agent failures come from design and coordination, not the model (the MAST study). A bigger model will not fix them. | 21 |
| Three topologies | Centralized (supervisor-worker), decentralized (swarm), hierarchical (teams of teams). | 21 |
| Shared state and message passing | **Shared state:** all agents read and write one state object. Simple, and safe when execution is sequential. **Message passing:** explicit messages, for when parallelism is real or agents run on different machines.<br>Shared state by default. | 21 |
| The protocol stack | **MCP:** tool access. **A2A:** agent-to-agent task delegation, with Agent Cards for discovery. **ACP:** messaging and negotiation. **ANP:** open-internet discovery.<br>Most production picks MCP + A2A. Inside one LangGraph app, shared state is enough. | 21 |
| Delegation | How the supervisor assigns work: static rules, LLM routing, capability-based, semantic, or load-based. | 21 |
| Aggregation | How the supervisor combines outputs: concatenate, synthesize with an LLM, vote, rank and select, or reduce. | 21 |
| Namespace per worker | Two workers writing one key means the last write wins, with no error. Give each worker its own key, or use a reducer. | 21 |
| Explicit conflict resolution | When workers disagree, the rule must be decided: last write, priority, vote, or the supervisor arbitrates. It goes in the ADR. | 21 |
| Three coordination failures | **Deadlock** (A waits for B, B waits for A): timeout, then abort. **Cascade** (B trusts A's bad output): validate each worker's output before passing it on. **Circular delegation** (supervisor, worker, supervisor again): a max-depth guard. | 21 |
| MAST | A taxonomy of 14 failure modes in 3 categories: specification and design (about 42%), inter-agent misalignment (about 33%), task verification (about 21%). | 21 |
| Five primitives | **Lock:** one writer at a time. **Lease:** a lock that expires. **Consensus:** vote, arbitrate or retry. **Resource arbitration:** FIFO, priority or round-robin. **Saga:** undo the completed steps in reverse when a later step fails. | 21 |
| Do not over-engineer | Sequential graphs need zero locks. Most capstones need 0 to 2 primitives. | 21 |
| Inject, observe, fix, verify | Break the system on purpose, watch it fail, apply the defence, and re-run to see it blocked. | 21 |

## Debugging

| Concept | In one line | Week |
|---|---|---|
| Why it is hard | Multi-agent bugs are non-deterministic and span agents. The bug looks like worker B but started in worker A. | 22 |
| Trace | One `trace_id` links the whole chain, from the question to the final answer. Each LLM call and tool call is a child span. Read it top-down to find the stage where the failure started. | 22 |
| JSON-lines trace | One structured record per step, so it can be filtered by agent, tool or error. | 22 |
| OpenTelemetry GenAI conventions | The standard `gen_ai.*` attribute names. Emit to this shape, not to one vendor's. Put prompts and responses in span events, not attributes. | 22 |
| `temperature=0` is not deterministic | The same input can still fail only sometimes. That is why replay is needed. | 22 |
| Record and replay | Record the LLM's decisions to a cassette (JSONL). Replay runs the same code with the model off: deterministic, free, in milliseconds. | 22 |
| Record decisions only | Record the LLM's decisions and let the tools run for real. A cassette that also freezes tool outputs replays a success even after the tool is broken. | 22 |
| Regression test by structure | Do not compare exact tokens. Check that the new code calls the same tools in the same order as the golden trace. | 22 |
| Cost-explosion diagnosis | Group cost by (agent, tool) on the trace. The outliers point at bugs: too many plan steps, retry loops, circular delegation. | 22 |
| Load testing | Locust runs N concurrent users with varied questions. Report p50, p95 and p99 latency, error rate, tokens and throughput. | 22 |
| What load tests catch | Provider rate limits (429) come first. Then connection-pool exhaustion. Saturation is not linear: 40 users fine, 45 catastrophic. | 22 |
| Five failure categories, again | The Week 14 framework holds at multi-agent scale. Keep a map of every defence, its category and where it is tested. | 22 |
| Debugging workflow | Reproduce (record and replay), trace, isolate (which agent and tool), fix, verify (replay the golden trace). | 22 |
| M4 and DR #4 | Five items: the artifact, a load test, taxonomy review #2, ADR v4 and a one-pager. A justified single agent is a full pass. | 22 |

## Source

Slide decks for Weeks 19 to 22, in the `Slides` folder.
