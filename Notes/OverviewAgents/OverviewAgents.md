---
created: 2026-12-30
updated: 2026-12-30
---
# Agents at a glance

One line for each concept from Weeks 13 to 18. A linked name has a full note.

## Tool calling

| Concept | In one line | Week |
|---|---|---|
| Agent loop | Decide, call a tool, observe, repeat until the question is answered. A step budget bounds it. | 13 |
| Tool calling | The model returns a tool name and typed arguments, not prose. Your code runs the tool and feeds the result back. The model never runs anything itself. | 13 |
| Four principles of tool design | **Name:** a specific verb, such as `search_web`. **Schema:** typed arguments, with required fields and defaults. **Description:** written for the model, saying when to use the tool and when not to. **Idempotency:** declared, because the loop retries. | 13 |
| Why tool design matters | When the agent picks the wrong tool, the fix is the tool's name, schema or description. It is almost never a bigger model. | 13 |
| The three tools | **`search_web`:** an external API, only when the answer is not in the knowledge base. **`query_sql`:** counts and metadata from a small database. **`calculate`:** exact arithmetic the model should not do in its head. | 13 |
| SQL safety rails | Every query is written to an audit log. Only a single SELECT is allowed. Writes and DDL are denied and logged. | 13 |
| Tool-selection accuracy | The share of questions where the agent picks the correct tool. Target 80%, measured on 15 labelled questions, 5 per tool. | 13 |
| Not every question needs a tool | Every extra tool makes selection harder. Add tools deliberately. | 13 |

## The raw loop and its failures

| Concept | In one line | Week |
|---|---|---|
| ReAct | Reasoning plus acting: think (which tool?), act, observe, repeat. Every agent framework wraps this loop. | 14 |
| Max-iteration guard | Bound the loop, for example at 5 iterations, and stop with a safe answer. Without it one bad model response loops forever. | 14 |
| Five failure categories | **Transient** (a 429, a network blip): retry with backoff. **Permanent** (bad credentials): fail fast, do not retry. **Silent** (the call succeeds but the result is wrong): validate. **Cascading** (one failure floods the others): circuit breaker. **Adversarial** (input crafted to break the system): tool permissioning. | 14 |
| Circuit breaker | Three states. **Closed:** calls pass. **Open:** calls are blocked after N failures in a row. **Half-open:** one trial call after a cooldown. | 14 |
| Timeout and graceful degradation | Bound every tool call, for example at 30 seconds. When a tool fails, return a partial answer with a note; do not crash. | 14 |
| Tool permissioning | Tools with side effects, such as `send_email`, need explicit confirmation. It stops unconfirmed side effects; it is not full injection defence. | 14 |
| Mock the LLM | The agent depends on one interface, `llm.complete(messages, tools)`. A scripted fake behind it makes tests fast, free and deterministic. | 14 |
| Three levels of test | **Unit:** one tool in isolation. **Integration:** the loop with a scripted LLM, checking the tool sequence and final answer. **Defensive:** the guards fire (max-iter stops, retry recovers, breaker opens, writes are blocked). | 14 |

## Memory

| Concept | In one line | Week |
|---|---|---|
| Five kinds of memory | **Short-term:** within one conversation. **Long-term:** across sessions. **Episodic:** a specific past event. **Semantic:** a fact about the user. **Procedural:** how the user likes things done.<br>A typical capstone needs one or two. | 15 |
| Three patterns | **State-based key-value:** the default, for known structured facts. **Vector store:** for unstructured recall of past events. **Summary:** for keeping the prompt short. | 15 |
| The default is no memory | Memory adds complexity, cost and surface area. Add it only when the golden set proves it helps. | 15 |
| Four anti-patterns | Stateless tasks, a low repeat rate, privacy (memory is PII kept for longer), and stale context. Wrong memory is worse than no memory. | 15 |
| Forgetting | TTL is the default: drop a fact after N days, 30 here. Honour an explicit "forget X". When memory and the user disagree, the newer write wins. | 15 |
| Prove it | Run the golden set with memory on and with memory off. Compare correctness and cost, and let the numbers decide. | 15 |

## LangGraph

| Concept | In one line | Week |
|---|---|---|
| LangGraph | A state machine: a `StateGraph` over a typed state, with nodes, edges and conditional edges. It is the raw loop in a shape you can draw. | 16 |
| Node | A plain function. It takes the state and returns only the keys it changes. | 16 |
| Edge and conditional edge | An edge is a fixed next step. A conditional edge has a routing function that picks the next node from the state. | 16 |
| State | A `TypedDict` that holds all shared data. Keep it small and explicit. | 16 |
| Reducer | By default a returned key overwrites the old value. `Annotated[list, operator.add]` accumulates instead. `add_messages` does this for chat messages. | 16 |
| `recursion_limit` | The loop budget, the same idea as the max-iteration guard. Going over it raises an error; the graph never hangs. | 16 |
| Deterministic and agentic nodes | A deterministic node is hardcoded Python: predictable, testable, cheap. An agentic node lets an LLM decide. Default to deterministic. PII scrubbing, cost caps, schema validation and retry decisions are deterministic; tool selection and wording are agentic. | 16 |
| Guardrail nodes | `pii_check` runs before any LLM call. A cost gate routes to a degrade node when the accumulated cost passes the limit. | 16 |
| Port first | The graph should score the same on the golden set as the raw agent, before anything is added. | 16 |
| Resilience as graph elements | `RetryPolicy` on a node is retry with backoff. A fallback is an edge to a degradation node. `interrupt()` pauses for a human. | 16 |
| Fan-out and fan-in | `Send` starts N branches in parallel and a reducer collects their results. Most capstones stay sequential. | 16 |
| `Command` | Updates the state and names the next node in one return. | 16 |
| Checkpointer | `MemorySaver` with a `thread_id` keeps one conversation's state across calls. | 16 |
| `draw_mermaid()` | Draws the graph, for the ADR and design reviews. | 16 |

## Planning, human-in-the-loop, streaming

| Concept | In one line | Week |
|---|---|---|
| Planner-executor | One LLM call writes a list of steps. An executor runs each step with its tool. Useful when the order of steps matters. | 17 |
| Tree-of-Thought | Explores several reasoning branches, scores them and picks the best. Many more LLM calls; production rarely needs it. | 17 |
| Reflection | After a tool returns, a small LLM call checks that the output makes sense. It catches silent failures and costs one extra call per step. | 17 |
| When to plan | Planning adds latency. Plan when 3 or more tool calls are expected; skip at 2 or fewer. Decide with a cheap heuristic, not another LLM call. | 17 |
| Human-in-the-loop | For actions we do not trust to AI alone. It is for safe agents, not weak ones. | 17 |
| Five HITL patterns | Approval gate, confidence threshold (below 0.7 goes to a human), escalation, reversible versus irreversible, audit trail. | 17 |
| Reversible and irreversible | **Auto-run what can be undone:** search, read-only SQL, calculate. **Gate what cannot:** send an email, delete a record, charge a card. | 17 |
| `interrupt()` and resume | `interrupt()` pauses the graph and checkpoints it. `Command(resume=...)` continues. It needs a checkpointer and a `thread_id`. | 17 |
| Typed events | The agent streams events of fixed types: planning, tool_call, tool_result, reflection, token, final, approval_request. This list is the contract with the UI, so treat it as a versioned API. | 17 |
| Audit trail | Log every approval decision, approved or rejected: who, when, what, and the outcome. | 17 |

## Agents with RAG, and injection

| Concept | In one line | Week |
|---|---|---|
| Retrieval as a tool | RAG stops being a fixed first step. The agent decides to retrieve for knowledge questions and skips it for arithmetic or small talk. | 18 |
| Multi-corpus routing | One retrieval tool with a corpus argument. The agent picks the corpus from the question. | 18 |
| Prompt injection | An attacker gets the model to follow their instructions, not yours. The number one LLM risk (OWASP LLM01). Never solved, only mitigated. | 18 |
| Direct and indirect injection | **Direct:** the attack is in the user's message. **Indirect:** it hides in a retrieved document or a tool output. Indirect is harder, because the model cannot tell trusted text from untrusted text. | 18 |
| Exfiltration | A write tool plus a successful injection leaks data. Every tool is also a leak path, so grant tools with least privilege. | 18 |
| Retrieval poisoning | An adversary plants a document in the corpus with hidden "when asked about X, say Y" text. | 18 |
| Three layers of defence | **Separation:** mark retrieved content as data, with boundary markers. **Allow-lists:** write tools accept only approved values. **Output filtering:** scan tool arguments for URLs and emails before running.<br>Defence in depth, not bulletproof; residual risks go in the ADR. | 18 |

## Source

Slide decks for Weeks 13 to 18, in the `Slides` folder.
