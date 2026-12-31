---
created: 2026-12-30
updated: 2026-12-30
---
# Foundations at a glance

One line for each concept from Weeks 1 to 5. A linked name has a full note. Golden set, judge and the other evaluation ideas from Week 5 are in [Evaluation at a glance](../OverviewEvaluation/OverviewEvaluation.md).

## Framing the system

| Concept | In one line | Week |
|---|---|---|
| Agent | A loop that uses an LLM to decide what to do next. | 1 |
| Capability spectrum | Chatbot, Q&A app, workflow automation, agentic system. Each step adds autonomy. | 1 |
| Four patterns | RAG when knowledge changes and answers must be grounded. Fine-tuning for a stable style or a narrow skill. Long-context when the content is small and self-contained. Agent frameworks when the task needs tools or multi-step planning. | 1 |
| When not to use AI | If cost, latency, regulation or determinism rules AI out, choose the boring tool: a database, a calculator or an API. | 1 |
| [Eight KPIs](../Kpis/Kpis.md) | Task success, grounded response, hallucination rate, retrieval hit rate, tool success rate, cost per query, latency P50 / P95, escalation rate. | 1, 6 |
| Living ADR | A one-page decision record in Markdown. It changes as you learn, and you defend it at each design review. | 1 |
| Solution Framing Canvas | Seven fields: inputs, tools, memory, outputs, autonomy level, decision boundaries, success metrics. | 1 |

## Python for AI

| Concept | In one line | Week |
|---|---|---|
| Pydantic | Typed models that validate inputs and LLM outputs. A bad value fails loudly and names the field that broke. | 2 |
| async and await | While one I/O call waits, the event loop runs the others. Ten calls finish in about the time of one. | 2 |
| `asyncio.gather` | Fire N calls together and collect the results in order. | 2 |
| Batching | Send the calls in groups, such as 10 at a time, because of rate limits, memory and cost. | 2 |
| Retry with exponential backoff | Try up to 3 times and wait 1 s, 2 s, 4 s between tries. | 2 |
| Structured logging | One JSON line per call: prompt, latency, retries, cost. The same log later feeds the KPIs. | 2 |
| Secrets | Keys live in `.env`, are loaded with python-dotenv, and `.env` is in `.gitignore`. | 2 |
| SQLite | A database in one file, built into Python. Enough for a few thousand rows. | 2 |

## The API

| Concept | In one line | Week |
|---|---|---|
| FastAPI | Wraps the pipeline as `/ask`. The Pydantic models give request validation (a 422 for bad input) and the docs page for free. | 3 |
| `/health` | Returns ok. Monitoring and smoke tests call it to know the service is alive. | 3 |
| Streaming | An async generator yields chunks and `StreamingResponse` sends them. With `stream=True` the chunks come from the LLM itself. | 3, 4 |
| Tests | Check the deterministic behaviour of your code with the LLM mocked. Test what you wrote; mock what you imported. | 3 |
| API contract | The request and response models are the contract. Add optional fields freely. Move to `/v2` only on a breaking change, and run the old version in parallel for two weeks. | 3 |
| Schema versioning | Every answer carries `schema_version`. A new optional field needs no bump. Removing, renaming or changing the type of a field does. | 4 |

## LLM basics

| Concept | In one line | Week |
|---|---|---|
| Token | The unit the model works in, about 4 characters of English. Other languages and code differ, so check with the real tokenizer. | 4 |
| Cost formula | Prompt tokens × input rate + completion tokens × output rate. Long prompts and long outputs both cost. | 4 |
| Latency | TTFT (time to first token) is what the user feels. Total time is TTFT plus output tokens × the gap between tokens. | 4 |
| tiktoken and `response.usage` | tiktoken counts tokens before the call, as a guard on prompt size. `response.usage` is what was billed, so cost comes from it. | 4 |
| Structured outputs | Three ways: Pydantic + parse (brittle), JSON mode (valid JSON, no schema), tool-calling (schema declared up front). Default to tool-calling. | 4 |
| Timeouts | 30 seconds for one call, 5 minutes for a whole batch. Do not retry in the middle of a stream; retry the whole call. | 4 |
| Model choice | Pick the cheaper model unless quality fails. `gpt-4o` costs about 15 times more than `gpt-4o-mini` on input. | 4 |

## Prompting

| Concept | In one line | Week |
|---|---|---|
| Structured prompt | Five blocks: Role, Task, Context, Examples, Format. | 5 |
| Few-shot | Two or three worked examples in the prompt. They beat elaborate instructions when format or style matters. | 5 |
| Tool-aware prompt | Name each tool and say when to use it, not just list them. | 5 |
| Critic-Creator loop | One prompt drafts, a second critiques with the rubric, the first revises. Two or three rounds, stopping when the critic is satisfied. | 5 |

## Source

Slide decks for Weeks 1 to 5, in the `Slides` folder.
