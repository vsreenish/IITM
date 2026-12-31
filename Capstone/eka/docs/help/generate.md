# Help: answer generation

## stage.generate — Answer generation
> Writing the answer from the retrieved chunks, with citations, or declining when they do not contain it.

**What it is.** The question and the retrieved chunks go to a model with instructions to answer only from that text and to cite it.

**Why it matters.** This is where grounding is won or lost. A model that answers from its own memory when the chunks are silent is hallucinating, however plausible the answer.

**What to watch.** Grounded response rate, abstention accuracy, cost per query and latency.

*Source: Week 5 (prompting, structured output), Week 6*

## generate.fake-extract — Stand-in answerer (offline)
> Returns the sentence from the top chunk that shares most words with the question. No model.

**What it is.** A rule, not a model. It copies one sentence from the best chunk, cites that chunk's sections, and declines when the best retrieval score is below a threshold. It reports token counts so cost tracking is exercised.

**When to use it.** To prove the pipeline end to end, and to rehearse failure handling with injected errors and delays.

**When not to.** For any judgement about answer quality.

**What to watch.** That every question produces a record with cost, latency, sources and retries.

**At your size.** Instant.

*Source: Week 3 (fake model for tests), Milestone 1 (`--fake` baseline)*

## generate.fake-extract.abstain_below — Decline below this score
> If the best chunk's similarity score is under this value, the answer is "I don't know".

This is the simplest confidence gate: weak retrieval means do not answer. Set too high, good questions are declined; too low, questions the documents cannot answer get an answer anyway.

*Source: Week 10, Week 12*

## generate.fake-extract.delay_ms — Simulated delay
> Pretend time per answer in milliseconds, so latency has something to measure.

When every model in a run is a stand-in, the clock is simulated and nothing actually waits. When a real model is also in the run, the real clock is used and the stand-in really waits this long.

*Source: plan section 8*

## generate.fake-extract.fail_rate — Injected failure rate
> Share of calls that fail on purpose, to exercise retries and error recording.

Each failed attempt is retried with a growing pause, up to three attempts. A question whose three attempts all fail is recorded as an error and counted as not successful. Zero means never fail.

*Source: Week 2 (retry with backoff), Week 12*

## generate.fake-extract.seed — Failure seed
> Fixes which calls fail, so a run with injected failures can be repeated exactly.

*Source: plan section 8*

## generate.grounded — Grounded answer with citations
> A chat model answers from the retrieved chunks only, cites them, and says "I don't know" when they do not hold the answer.

**What it is.** The retrieved chunks are shown to the model as numbered excerpts, with the instruction to use only them and to cite the excerpt behind each claim. Three checks surround the model. If the best chunk scores below a threshold, the answer is declined and the model is not asked. If the model replies that it does not know, that is a declined answer. Every citation is checked against the excerpts that were really shown; a made-up one is removed.

**When to use it.** For every run whose answer quality you want to read. It is the answerer the capstone's assistant serves.

**When not to.** For wiring tests and demos without a key: use the stand-in.

**What to watch.** Task success and grounded response rate from the judge, abstention accuracy on the questions that should be declined, cost per query and latency.

**At your size.** With three chunks of 500 characters a question sends about 500 tokens: a small fraction of a cent on `gpt-4o-mini`, and about a second.

*Source: Week 12 mini project (grounded question answering: citations and abstention), Week 6 (first RAG answer)*

## generate.grounded.model — Answering model
> The chat model that writes the answer. The choices are the models listed in models.yaml.

A larger model follows the "only from the excerpts" instruction more reliably and costs more per question. The course's pipeline answers with `gpt-4o-mini`. To offer another model here, add it to `models.yaml` with its price and the name of its API key.

*Source: Week 4 (tokens and cost), Week 6*

## generate.grounded.abstain_below — Decline below this score
> If the best chunk's similarity score is under this value, the answer is "I don't know" and the model is not asked.

The confidence gate in front of the model. The right value depends on the embedding model: scores from different embedders are on different scales, so a threshold tuned for one does not carry over to another. Set too high, good questions are declined; too low, the model is asked about text that does not hold the answer.

*Source: Week 12 mini project (retrieval threshold, default 0.30), Week 10*

## generate.grounded.temperature — Temperature
> How much the model's wording may vary. At 0 it picks the most likely words every time.

Keep it at 0 for measuring: the same question then gets nearly the same answer in every run, so a change in the numbers comes from the setting you changed and not from chance.

*Source: Week 5 (prompting), Week 12 mini project (temperature 0)*
