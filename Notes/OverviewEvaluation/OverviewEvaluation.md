---
created: 2026-12-30
updated: 2026-12-30
---
# Evaluation at a glance

One line for each concept about measuring, from Weeks 3, 5, 6, 7, 11 and 12. A linked name has a full note.

## Testing and evaluation

| Concept | In one line | Week |
|---|---|---|
| Testing and evaluation | A test asks "did the code path behave?", with the LLM mocked, on every commit. An evaluation asks "are the outputs any good?", with a golden set and a judge, on every prompt change or model swap. | 3, 5 |
| The eval problem | The same prompt gives several valid answers, so `assert answer == expected` fails on correct ones. Evaluate properties, not strings: accurate, grounded, right format. | 5 |

## Golden set

| Concept | In one line | Week |
|---|---|---|
| Golden set | A curated set of questions with the answer each should get. It is the ground truth for every later KPI. Four fields per entry: id, question, ideal_answer, notes. | 5 |
| The mix | Of 20 questions: 14 happy path, 4 harder (multi-hop), 2 edge cases where the answer is not in the documents and the system should refuse. | 5 |
| Size | 20 to learn anything, 50 for an early signal you can trust, 100 or more for production. Twenty great questions beat a hundred careless ones. | 5 |
| Sourcing | **Best:** real questions from users or support tickets. **Avoid:** questions written to make the system look good.<br>Lean toward the hard ones. | 5 |

## LLM judge

| Concept | In one line | Week |
|---|---|---|
| [Rubric scoring](../LlmJudge/LlmJudge.md) | The judge scores each dimension from 1 to 4. Week 5 used accuracy, groundedness and format. A coarse scale is more reliable than 1 to 10. | 5 |
| Pairwise | Ask the judge which of two answers is better, and why. Judges are better at relative calls, so this is more stable and catches small differences. | 5 |
| Three biases | **Length:** longer answers win, even when wrong. **Position:** the first option wins. **Self:** the judge prefers its own model's style. | 5 |
| Mitigations | Flip the position at random. Use a strong judge. Read 10% of the judgements yourself: trust the judge at 90% agreement, otherwise fix the rubric. | 5 |

## Measuring

| Concept | In one line | Week |
|---|---|---|
| [KPI snapshot](../Kpis/Kpis.md) | The same eight-row table every week. A capability that does not exist yet is N/A with its arrival week, never 1.0. | 6, 11 |
| Baseline first | Record the numbers before changing anything. Without a reference point you cannot claim an improvement. | 7 |
| Measurement loop | Capture the baseline, change one thing, re-measure with the same script and golden set, write down what moved. | 7 |
| Picking a winner | Hit rate first, then cost, then latency. Take the lowest-cost combination within 1 to 2 hit-rate points of the best. | 7 |
| Everything looks similar | That is a finding too. It means the thing you varied is not a high-leverage choice for this corpus. | 7 |
| Week 6 baselines | Acceptable and good: task success 12 and 16 of 20, grounded rate 80% and 95%, retrieval hit 14 and 18 of 20, cost per query under $0.01 and $0.005, latency P95 under 3 s and 1.5 s. | 6 |

## RAGAS

| Concept | In one line | Week |
|---|---|---|
| Four metrics | Faithfulness: is the answer supported by the context? Answer relevance: does it address the question? Context precision: are the top-K chunks relevant? Context recall: was everything the ideal answer needs retrieved? | 11 |
| Which layer | A low faithfulness or relevance points at generation. A low precision or recall points at retrieval. Confirm before fixing: a low answer metric often has a retrieval cause. | 11 |
| What RAGAS needs | For each row: question, answer, retrieved contexts, ground truth. An LLM judge gives a score from 0 to 1 per question. | 11 |
| Faithfulness, groundedness, hallucination | Faithfulness is supported claims divided by total claims. Groundedness (KPI 2) is the same number. Hallucination rate (KPI 3) is 1 minus faithfulness: the density of unsupported claims, not the share of bad answers. | 11 |
| A change of ruler | A different judge or metric is a different instrument. 0.94 from the Week 5 judge and 0.91 from RAGAS is not a regression. Compare like with like, and note the method in the snapshot. | 11 |
| Evaluation has a price | About 80 judge calls for 20 questions and 4 metrics, $0.20 to $1.00 per live run. Develop on the free offline path, dry-run 5 questions, run live for baselines and release candidates. | 11 |
| Eval as code | A pytest suite that runs offline on every commit and live on demand. A one-off notebook rots and cannot gate a deploy. | 11 |
| Contexts come from retrieval | The harness gets the chunk text from the retrieval layer directly, so the production answer stays lean and evaluation does not change it. | 11 |
| Thresholds | Set each bar just below your own live baseline. A real regression trips it and judge noise does not. A bar on the floor tests nothing. | 11 |
| Run manifest | Stamp every result with the run id, `kb_version`, prompt version, judge model and RAGAS version. Never add up results across two `kb_version`s. | 11 |
| Cache-hit and cache-miss accuracy | If answers from the cache are less accurate than fresh ones, the cache is serving stale answers. | 11 |
| The neighbours | **DeepEval:** pytest-style, good for failing a build. **TruLens:** a dashboard for tracing live traffic. | 11 |

## Debugging RAG

| Concept | In one line | Week |
|---|---|---|
| Classify first | "The answer is wrong" is not a diagnosis. Every failure fits one of four buckets: retrieval, generation, prompt, infra. | 12 |
| Retrieval failure | The needed chunk is missing or ranked low, or distractors sit on top. Fix recall with a higher top-K or query expansion; fix precision by retuning hybrid, the reranker or the chunk size. | 12 |
| Generation failure | The right chunks came back, but the answer has a claim that is in none of them, or wanders off topic. Lower the temperature and tighten the grounding rule. Do not touch retrieval. | 12 |
| Prompt failure | The "answer only from context" line is gone, or an old template is in use. Restore it and pin the template version. | 12 |
| Infra failure | A stale cache hit returned another question's answer, or a stage timed out. Fix the cache key or invalidate; add retry with backoff and a timeout budget. | 12 |
| The workflow | Reproduce, narrow (get the trace), isolate (the first stage whose output is wrong), fix (one smallest change), verify (re-run the eval suite). | 12 |
| Trace | The input and output of every stage for one query: embed, cache, retrieve, rerank, prompt, generate. Scan for the one outlier. It is also the cost and latency readout. | 12 |
| Design review rubric | Five dimensions, each scored 1 to 4: problem framing, trade-off articulation, KPI reporting, failure handling, ADR quality. | 12 |

## Source

Slide decks for Weeks 3, 5, 6, 7, 11 and 12, in the `Slides` folder.
