# Help: metrics and concepts

## metric.task_success_rate — Task success rate
> Share of questions handled correctly, counting a correct refusal as a success.

For an answerable question: the judge finds the answer correct against your ideal answer. For a question the documents cannot answer: the system declined or escalated. With 20 questions, one question is 5 points.

*Source: Week 6 (eight KPIs), Milestone 2 guide*

## metric.grounded_response_rate — Grounded response rate
> Of the answers given, the share supported by the retrieved text.

Declined answers are left out. An answer can be correct but ungrounded (the model knew it anyway) and grounded but wrong (it misread the text).

*Source: Week 6, Week 11*

## metric.hallucination_rate — Hallucination rate
> Of the answers given, the share not supported by the retrieved text. Lower is better.

Defined as 1 minus the grounded response rate.

*Source: Week 6*

## metric.retrieval_hit_rate — Retrieval hit rate (document)
> Share of answerable questions where every expected document was among the retrieved chunks.

Counted over answerable questions only. It uses the answer key's expected sources, so it does not depend on the answering model or the judge. If this is low, fix retrieval or chunking before touching the prompt.

*Source: Week 6, Week 9*

## metric.retrieval_hit_rate_section — Retrieval hit rate (section)
> Stricter: every expected section, not just the document, was covered by a retrieved chunk.

A document-level hit can still miss: the right policy but the wrong paragraph. This number separates chunking strategies better than the document-level one.

*Source: Week 9, plan section 7*

## metric.mrr — Mean reciprocal rank
> How high the first relevant chunk sits: 1.0 means always first, 0.5 means second on average.

For each question take 1 divided by the rank of the first chunk that covers an expected section (0 if none), then average. It shows whether a reranker has room to help.

*Source: Week 9*

## metric.tool_success_rate — Tool success rate
> Successful tool calls divided by all tool calls. Not applicable until tools arrive in Week 13.

Shown as N/A, never as zero, while the system has no tools.

*Source: Week 6, Week 13*

## metric.cost_per_query_usd — Cost per query
> Average cost of one question: question embedding, answer and judge, at list prices.

Computed from recorded token counts and a versioned price table. The judge is included because that is what an evaluation run costs; the figure without the judge is what a user's question costs.

*Source: Week 4 (tokens and cost), Week 6*

## metric.cost_per_query_excl_judge_usd — Cost per query, excluding judge
> What one question costs in production, where no judge runs.

*Source: Week 4*

## metric.latency_p50_ms — Latency P50
> The typical time to answer: half of the questions were faster than this.

Measured from the question arriving to the answer returning (retrieval plus generation; the judge is excluded). In offline runs the time is simulated.

*Source: Week 6, Week 12*

## metric.latency_p95_ms — Latency P95
> The slow end: 95% of questions were faster than this.

Users remember the slow answers, so P95 matters more than the average. With 20 questions it is effectively the slowest one, and a single retry can move it a long way.

*Source: Week 6, Week 12*

## metric.escalation_rate — Escalation rate
> Share of questions handed to a human. Not applicable until human hand-off arrives in Week 17.

Shown as N/A, never as zero, until escalation exists.

*Source: Week 6, Week 17*

## metric.abstention_accuracy — Abstention accuracy
> Of the questions the documents cannot answer, the share the system declined.

The counterpart to hit rate for unanswerable questions. An assistant that answers everything scores zero here.

*Source: Week 12, Milestone 1 guide (hard questions)*

## concept.run — Run
> One configuration measured once against the golden set, with everything recorded.

A run stores its configuration, the version of the documents, golden set, code and price table, every answer, every retrieved chunk, every model call and the resulting KPIs. Runs are never edited or deleted, so any number can be traced back to the run that produced it.

*Source: Week 11 (evaluation as code), plan section 8*

## concept.offline-mode — Offline stand-ins
> Rule-based replacements for the models, used to prove the system is wired correctly.

A run that uses any stand-in is labelled offline. Its numbers show that every stage ran and every record was written. They say nothing about answer quality, and offline runs are never compared with live runs.

*Source: Week 3, plan section 8*

## concept.decision — Decision record
> A note of which run was chosen, which were rejected, why, and when to look again.

The record points at run ids, so the numbers behind the choice can always be found. Exporting it produces an evidence table for an ADR. The reasoning in the ADR is yours to write.

*Source: Week 1 (ADRs), plan section 8*

## concept.golden-set — Golden set
> Your questions with your own ideal answers and the place in the documents where each answer lives.

It is the ruler for every run. If a question, an answer or an answer key changes, later runs are measured against a different ruler and the workbench warns before comparing them with earlier ones.

*Source: Week 5, Milestone 1 guide*

## concept.one-change — Change one thing at a time
> If two settings change between runs, you cannot tell which one moved the numbers.

Copy a baseline, change a single setting, run, compare. The comparison warns when more than one stage differs.

*Source: Week 7 (experiments), Week 9*
