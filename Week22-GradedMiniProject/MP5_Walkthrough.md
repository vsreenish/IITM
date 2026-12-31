# MP5 · Agent Crew — a walkthrough

This guide helps you build the Week 22 graded mini project. It explains what each
part has to do and how to check it. It does not contain the finished code. The code, the
extension and the reflection are yours to write.

Time needed: about one to two hours if you follow the steps in order.

## What you are building

A small crew of three agents that pass work to each other:

1. The **planner** reads the task and decides which topics to research.
2. The **worker** researches those topics and writes a draft.
3. The **reviewer** checks the draft. It either approves it or sends it back with feedback.

If the reviewer sends it back, the worker revises and the reviewer checks again. A limit
called `MAX_REVISIONS` stops this from going round forever.

Everything runs offline. There is no LLM and no API key. The "agents" are plain Python
functions, and LangGraph connects them.

## Before you start

- Open `AI-RAG_MP5_Notebook_Starter.ipynb` and save a copy under your own name. Work in the copy.
- Read `AI-RAG_MP5_Brief.md` once. It is one page.
- Run the first two code cells (setup and shared setup). The setup cell installs LangGraph
  if it is missing, so the first run needs an internet connection.
- Only Section 1 has code for you to write. Sections 2 to 5 are provided. Do not change them.

## Three things to understand first

### 1. The state is one shared dictionary

`CrewState` is a dictionary that every agent reads from and writes to. Look at its fields in
the shared setup cell: `task`, `plan`, `findings`, `draft`, `feedback`, `approved`,
`revisions`, `calls`.

Each agent function receives the whole state and **returns only the fields it wants to
change**, as a small dictionary. LangGraph merges that into the state. You never edit
`state` directly.

### 2. `calls` and `revisions` are updated in different ways

This is the one detail that catches people out.

- `calls` is declared with a reducer (`Annotated[int, operator.add]`). LangGraph **adds**
  whatever you return to the current total. So each function returns the number of calls
  it just made, which is 1.
- `revisions` has no reducer. Whatever you return **replaces** the old value. So the worker
  has to read the current value from the state and return that value plus one.

If your call count or revision count looks wrong later, check this first.

### 3. `route` is not an agent

`route` does not change the state. It looks at the state after the reviewer has run and
returns the name of where to go next. Look at this line in the wiring cell:

```python
g.add_conditional_edges("reviewer", route, {"worker": "worker", END: END})
```

The dictionary lists the only two answers `route` may return: the string `"worker"`, or the
constant `END` (already imported in the setup cell).

## Step 1 — `planner`

**Its job:** turn the task into a list of topics.

- The topics are the keys of `CORPUS` (`leave`, `vpn`, `expense`) that appear in the task text.
- If the task mentions none of them, the plan is a list with one item: the task itself. This
  matters for Section 5. An unknown topic must still reach the worker, so that the research
  finds nothing and the failure path runs.
- Return the plan and one call.

**Things to think about**
- The task might use capital letters. `research()` in the shared setup lowercases before it
  matches. Do the same.
- The plan must always be a list, even when it has one item.

**Check it** by calling it directly in a spare cell, before you write anything else:

```python
planner({"task": "summarize the leave and vpn policies"})
planner({"task": "summarize the travel policy"})
```

The first should give two topics. The second should give the whole task as the one topic.

## Step 2 — `worker`

**Its job:** do the research and write the draft. On later passes, fix what the reviewer asked for.

The function has two cases. Decide which case you are in by looking at whether the state
already has a draft.

**First pass (no draft yet)**
- Call `research()` once for each topic in the plan, and join the results with a newline,
  so there is one line per topic.
- Return that text as both `findings` and `draft`.
- Do **not** add a title here. The first draft is meant to fail the review. That is what
  makes the review loop run.

**Revision pass (a draft already exists)**
- Read the reviewer's `feedback`. If it asks for a title and the draft does not have one,
  put `# Summary` and a newline in front of the findings.
- Return the new draft.

**In both cases** add one to `revisions` and return one call.

**Things to think about**
- The worker must use `state["plan"]`. If it reads the task instead, the planner has no
  effect and you lose the point of the exercise.
- Why save `findings` separately from `draft`? Because the reviewer needs to compare the
  draft with what the research actually found.
- The worker looks for a word in the feedback. That word must be one the reviewer really
  writes. The two functions have to agree on it.

## Step 3 — `reviewer`

**Its job:** judge the draft. It never rewrites it.

Approve only when both of these are true:

- **Titled** — the draft starts with `#`.
- **Grounded** — the findings are not empty, are not `"no data found"`, and appear inside the draft.

If either check fails, return `approved` as `False` and a `feedback` string that says what is
missing. If both pass, return `approved` as `True`. Always return one call.

**Things to think about**
- Work out the two checks as two separate true/false values first. Then build the feedback
  from them. It keeps the function easy to read.
- If both checks fail, the feedback should name both. There is only one revision available
  (see Step 4), so the worker needs to hear everything in one go.
- What should `feedback` be when the draft is approved?

## Step 4 — `route`

**Its job:** decide what happens after the review.

- If the draft is approved, finish.
- If the worker has already used `MAX_REVISIONS` passes, finish anyway. This is the guard.
- Otherwise send the draft back to the worker.

**Count the passes** so the numbers later make sense. `MAX_REVISIONS` is 2, and the first
draft counts as pass 1. So the crew gets one first draft and one revision. A normal run
goes: planner, worker, reviewer, worker, reviewer. That is 5 calls.

## Step 5 — Run All and check the output

Use **Restart & Run All**. Every cell should run without an error. Compare with this list.

| Section | What you should see |
|---|---|
| 2 · Wire the crew | A printed graph with `planner`, `worker`, `reviewer`, and two dotted arrows leaving `reviewer` |
| 3 · Leave task | plan `['leave']`, revisions taken `2`, approved `True`, crew node calls `5`, and a draft that starts with `# Summary` |
| 3 · Two-topic task | plan `['leave', 'vpn']`, and a draft with two lines of findings under the title |
| 4 · Comparison | crew `5` calls, single `3` calls, `1.7x` calls, both rated `titled+grounded` |
| 5 · Failure scenario | plan is the whole task, revisions taken `2`, approved `False`, and a draft that says `no data found` |

The latency numbers in Section 4 are different on every run. That is normal.

## If something goes wrong

| What you see | Likely cause |
|---|---|
| `NotImplementedError: TODO ...` | That function still has the starter's `raise` line in it |
| `GraphRecursionError` | `route` never returns `END`. Check the guard, and check that the worker adds one to `revisions` |
| A `KeyError` raised from the conditional edge | `route` returned something other than `"worker"` or `END` |
| Approved `True`, revisions taken `1`, calls `3` | The worker added the title on the first pass, so the review loop never ran |
| Approved `True`, revisions taken `1`, calls `5` | The worker returned 1 for `revisions` instead of the current value plus one |
| Calls much higher than 5 | A function returned the running total for `calls` instead of 1 |
| Section 5 shows approved `True` | The reviewer's grounded check does not reject `"no data found"` |

## The extension (your own)

The brief asks for one extension of your own, shown working. Pick one of the three kinds
and choose the details yourself.

- **A second review criterion.** Think of one more thing a good summary should have, that
  the reviewer can check with plain Python and the worker can fix in one revision.
- **A second worker.** Split the worker's job in two, or add another agent between the
  worker and the reviewer. Decide what each one owns.
- **Your own task.** Add your own entries to a corpus and run a multi-topic task on them.

**How to add it cleanly**
- Put it in new cells of your own, before Section 6. Leave the provided cells as they are.
- `build_crew()` always uses the four original functions. If your extension needs a
  different worker or reviewer, write your new functions under new names and wire a second
  graph in your own cell. The wiring cell in Section 2 shows you how.
- Add a short markdown cell that says what the extension is and what output proves it works.
- Remember the limit of one revision. If your new check fails together with the title
  check, the worker has to fix both in the same pass.

## The reflection (Section 6, graded)

Write this last, after your final Run All, because the latency numbers change on every run.
It should be 3 to 5 sentences, in your own words, using your own numbers.

Questions to answer:

1. For the simple task, did the crew give a better result than the single agent? Look at
   the quality column in Section 4.
2. What did the crew cost compared with the single agent? Quote the calls, latency and cost
   from your own table.
3. What did the reviewer actually catch? Could the single agent have got that right the
   first time?
4. In the failure scenario, did the crew produce a better answer? If not, did the reviewer
   and the guard add anything else?
5. So when is a crew worth its extra cost? The brief suggests three cases: independent
   review, work that can run in parallel, and a guard on a loop.

There is no single right answer. The brief asks for an honest judgment backed by the
numbers. "Simplest tool wins" is the idea from Week 19 it wants you to weigh.

## Before you submit

- Restart & Run All one last time. Every cell must run, top to bottom, with no error.
- Check that the reflection's numbers match the table in that final run.
- Check that the extension's output is visible in the notebook.
- Submit the way the earlier mini projects were submitted on Canvas. Check the assignment
  page for the file name it expects.
