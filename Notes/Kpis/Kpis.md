---
created: 2026-12-30
updated: 2026-12-30
---
# KPIs

## In one line

A rate is a count from one run: the questions that got a yes, divided by the questions counted.

## How it works

### How a rate is calculated

- Each question gets a yes or no.
- The rate is the yes answers divided by the questions counted. 16 correct out of 20 is 80%.
- The 1 to 4 scores of the [LLM judge](../LlmJudge/LlmJudge.md) are not averaged. They only decide the yes or no.

### Repeat runs

- They are not needed to calculate a rate. They show how far to trust it.
- With 20 questions, one question is 5 points. A change of one question is noise unless a repeat run agrees.

## In my project

`share_of_yes` in [kpi.py](../../Capstone/eka/src/eval/kpi.py#share_of_yes) works out every rate.

## Source

- Week 6: the eight KPIs.
- My project's help text: [metrics.md](../../Capstone/eka/docs/help/metrics.md).
