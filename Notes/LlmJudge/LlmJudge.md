---
created: 2026-12-30
updated: 2026-12-30
---
# LLM judge

## In one line

A stronger chat model marks each answer of the RAG system. It uses a rubric, my ideal answer and the retrieved chunks.

## How it works

For each question in the golden set, one at a time:

```
question → retrieve chunks → answering model writes the answer → judge marks it
```

The judge gets a rubric that says what each score from 1 to 4 means. Then it gets four things:

| The judge gets | Where it comes from |
|---|---|
| Question | Golden set |
| Ideal answer | Golden set |
| Retrieved excerpts | The retriever |
| Candidate answer | The answering model |

It returns three scores from 1 to 4, and its reasoning:

| Score | What it asks | Compared with |
|---|---|---|
| Faithfulness | Is every claim supported by the retrieved excerpts? | Retrieved chunks |
| Relevance | Does the answer address the question? | The question |
| Completeness | Does it contain the facts of the ideal answer? | Ideal answer |

A score of 3 or 4 passes. A score of 1 or 2 does not.

### Two things are decided by rule, not by the model

- **Correct.** An answer is correct when completeness is 3 or more and faithfulness is 3 or more. Plain code checks this.
- **A declined answer.** The judge model is not called. Declining is right exactly when the golden set says the question should be declined.

### Why the judge needs the chunks

The ideal answer says "20 days". The answering model also says "20 days". But no retrieved chunk says it. The model guessed, or knew it from its training.

If the judge saw only the two answers, it would give full marks. With the chunks, faithfulness is low, so the answer is not counted as correct. This is "correct but ungrounded".

### The judge is the ruler

- Every quality number comes from the judge. If the judge model or the rubric changes, the numbers before and after are not comparable.
- The judge can be wrong. Grade a sample by hand. Trust the judge at 90% agreement or better. Otherwise fix the rubric.
- The judge model is more capable than the answering model. Here `gpt-4o` judges and `gpt-4o-mini` answers.
- The judge runs at temperature 0 and replies in JSON, so code can read the scores. Scores can still differ slightly between two runs.
- The judge is the main cost of an evaluation run. In production no judge runs.

## In my project

- **The real judge** is `judge_rubric` in [judge.py](../../Capstone/eka/src/eval/judge.py#judge_rubric). The rubric is `RUBRIC_PROMPT` in the same file.
- **The stand-in judge** is `judge_fake` in [fakes.py](../../Capstone/eka/src/workbench/fakes.py#judge_fake). It is not a model. It counts shared words. "The limit is 40 pounds" and "the limit is not 40 pounds" score almost the same. It proves the wiring and says nothing about quality.
- **On the Run screen**, the Judge row chooses between "Stand-in judge (offline)" and "LLM judge (scoring rubric)".
- **One question at a time.** `answer_and_mark` in [runner.py](../../Capstone/eka/src/workbench/runner.py#answer_and_mark) does retrieve, generate and judge for one question.
- **Latency.** The judge's time is not counted. The user never waits for it.
- **Stored scores.** The workbench stores each score on a 0 to 1 scale: 1 → 0, 2 → 0.33, 3 → 0.67, 4 → 1.

Which KPIs come from the judge:

| KPI | Uses the judge? |
|---|---|
| Task success rate | Yes. "Correct" comes from the judge and the two rules. |
| Grounded response rate | Yes. Grounded means faithfulness is 3 or more. |
| Hallucination rate | Yes. It is 1 minus the grounded response rate. |
| Retrieval hit rate | No. It uses the expected sources in the golden set. |

## Check yourself

1. An answer scores faithfulness 4 but completeness 1. What probably went wrong? Do you fix the prompt or the retrieval first?

   > The answer says only what the chunks say, but it misses the facts of the ideal answer. So the chunks probably did not hold those facts. Check the retrieval hit rate first, and fix retrieval or chunking before the prompt. If the hit rate is fine, the right chunk was there and the model left the facts out. Then look at the prompt.

2. The answer matches the ideal answer word for word, but faithfulness is 1. Is it counted as correct?

   > No. Correct needs completeness 3 or more and faithfulness 3 or more. No chunk supports the answer, so the model guessed or knew it anyway. It is correct but ungrounded.

3. Why can the stand-in judge not be used for a decision?

   > It only counts shared words. A wrong answer that uses the same words as the ideal answer scores almost the same as a right one.

## Source

- Week 5: LLM judge, and the 90% agreement rule.
- Week 11: the judge prompt, the 1 to 4 scale and the success rule.
- Milestone 2 brief: faithfulness, relevance, completeness. Milestone 2 learner guide: `gpt-4o` as the judge model.
- The pairing of the brief's three scores with the Week 11 success rule is my workbench's own.
- My project's help text: [judge.md](../../Capstone/eka/docs/help/judge.md) and [metrics.md](../../Capstone/eka/docs/help/metrics.md).
