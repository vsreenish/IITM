# IITM Notes — topics

One row per topic folder. `tools/build_notes.py` reads this table to name, group and describe
the topics on `index.html`. Categories appear in the order they first show up here, so keep the
rows in this order: Course overview first, then the pipeline: Chunking, Embedding, Vector store, Retrieval, Answer generation,
Evaluation, then Agents, MCP and Engineering. A folder missing from the table still appears,
under "Uncategorized".

| Folder | Category | Topic | Summary |
|---|---|---|---|
| OverviewFoundations | Course overview | Foundations at a glance | Weeks 1 to 5 in one line each: framing the system, Python for AI, the API, LLM basics, prompting. |
| OverviewRag | Course overview | RAG at a glance | Weeks 6 to 10 in one line each: chunking, embedding, ingestion, retrieval, running it. |
| OverviewEvaluation | Course overview | Evaluation at a glance | Weeks 11 and 12 in one line each: golden set, LLM judge, RAGAS, debugging RAG. |
| OverviewAgents | Course overview | Agents at a glance | Weeks 13 to 18 in one line each: tools, the loop and its failures, memory, LangGraph, planning, injection. |
| OverviewMultiAgent | Course overview | Multi-agent at a glance | Weeks 19 to 22 in one line each: the reality check, architectures, coordination, debugging. |
| OverviewMcp | Course overview | MCP at a glance | Week 23 in one line each: what MCP is, client and server, transports, security. |
| LlmJudge | Evaluation | LLM judge | How a chat model marks each answer: what it is given, the three scores, and the two things decided by rule. |
| Kpis | Evaluation | KPIs | How a rate is calculated from one run, and what repeat runs are for. |
