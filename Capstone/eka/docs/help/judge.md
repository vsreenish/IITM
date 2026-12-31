# Help: judging

## stage.judge — Judge
> Scoring each answer against your ideal answer and the retrieved text.

**What it is.** The judge is the ruler. For every question it decides whether the answer is correct, and whether it is supported by the retrieved chunks (grounded).

**Why it matters.** Every quality number comes from the judge. If the judge changes, the numbers before and after are not comparable. A judge must itself be checked against your own grading before it is trusted.

**What to watch.** Agreement with your hand grading (trust at 90% or better), and the judge's cost, which can exceed the cost of answering.

*Source: Week 5 (LLM judge), Week 11*

## judge.fake-overlap — Stand-in judge (offline)
> Scores by counting shared words. A proxy: it cannot tell a right answer from a wrong one that uses the same words.

**What it is.** Completeness is the share of the ideal answer's words found in the answer. Faithfulness is the share of the answer's words found in the retrieved chunks. A declined answer is correct only when the question should not be answered.

**When to use it.** Wiring tests and offline runs only.

**When not to.** For any decision. "The limit is 40 pounds" and "the limit is not 40 pounds" score almost the same.

**What to watch.** Results are marked as proxy scores everywhere they appear.

**At your size.** Instant and free; the recorded cost is simulated.

*Source: Week 5, plan section 8*

## judge.fake-overlap.correct_at — Correct at or above
> Share of the ideal answer's words that must appear in the answer for it to count as correct.

*Source: plan section 8*

## judge.fake-overlap.grounded_at — Grounded at or above
> Share of the answer's words that must appear in the retrieved chunks for it to count as grounded.

*Source: plan section 8*

## judge.rubric — LLM judge (scoring rubric)
> A chat model marks each answer from 1 to 4 on three dimensions, against your ideal answer and the retrieved chunks.

**What it is.** The judge model is given a rubric that says what each score from 1 to 4 means, then the question, your ideal answer, the retrieved excerpts and the answer. It returns three scores and its reasoning. Faithfulness: is every claim supported by the excerpts? Relevance: does the answer address the question? Completeness: does it contain the facts of the ideal answer? Two things are decided by rule, not by the model. A declined answer is right exactly when the question should be declined. An answer is correct when completeness and faithfulness are both 3 or more.

**When to use it.** For every run whose quality numbers you will rely on.

**When not to.** Before you have checked it against your own grading of a sample. Trust it at 90% agreement or better; otherwise change the rubric.

**What to watch.** Its cost, which is larger than the cost of answering. Its reasoning for the answers it fails, in the Per question table. Scores can differ slightly between two runs of the same answers.

**At your size.** About 700 tokens in and 100 out for each answer. On `gpt-4o` that is roughly a third of a cent per question, so about six cents for 20 questions.

*Source: Milestone 2 brief (faithfulness, relevance, completeness), Week 5 and Week 11 (judge prompt, 1–4 scale, success rule); the pairing of the brief's dimensions with the Week 11 success rule is this workbench's*

## judge.rubric.model — Judge model
> The chat model that marks the answers. The choices are the models listed in models.yaml.

The Milestone 2 guide uses `gpt-4o`: a more capable model than the one that answers. Changing the judge changes the ruler, so numbers from runs with different judges are not comparable.

*Source: Milestone 2 learner guide (judge model), Week 11*
