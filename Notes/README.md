# IITM Notes — how this folder works

My own notes on what I figure out during the course and the capstone. Open `index.html` to
browse and search them.

## Layout

```
Notes/
  index.html          the search page (built, do not edit)
  topics.md           one row per topic: folder, category, name, summary
  README.md           this file
  tools/
    build_notes.py    builds the .html pages and index.html from the .md files
  _code/              coloured copies of the code files the notes link to (built, do not edit)
  LlmJudge/           one folder per topic
    LlmJudge.md       the topic's main note (the source)
    LlmJudge.html     the page (built, do not edit)
  OverviewRag/        one overview page per course phase (folder name starts with Overview)
```

## Rules

1. **One folder per topic.** The folder name is the topic in PascalCase, such as `LlmJudge`.
2. **One main note per topic, and it grows.** It is named after the folder. A new fact goes
   into the right section of that note. It does not get a new file.
3. **Markdown is the source.** The `.html` files are built from it.
4. **Extra pages only when they help.** The end of the file name says what kind of page it is:

   | File name ends with | Kind of page | Use it for |
   |---|---|---|
   | `Comparison.md` | Comparison | Two or more options side by side, such as dense vs BM25 |
   | `Steps.md` | Step by step | A setup or a procedure done in order |
   | `Mindmap.md` | Mindmap | The big picture of a whole stage |

5. **Categories follow the pipeline**: Chunking, Embedding, Vector store, Retrieval, Answer
   generation, Evaluation. Then Agents, MCP and Engineering. A category is added to `topics.md`
   when its first topic arrives.
6. **Plain style.** Short sentences. The course's own words. Tables for comparisons.
7. **Link to the code by file and function name**, not by line number. Line numbers move.
   Put the name after `#`: `[judge.py](../../Capstone/eka/src/eval/judge.py#judge_rubric)`.
   On the page, the link opens a coloured copy of the file at the line where that name is
   defined. The build prints a message when the name is no longer in the file.
8. **Name the language of a code block** (` ```python `), so the page shows it in colour.
9. **Bold the name of each item when one table cell lists several**, with the colon inside
   the bold: `**Unit:** one tool. **Integration:** the loop.` The page puts each item on its
   own line. A closing remark about the whole cell starts with `<br>`.

## Overview pages

Six pages, one per course phase, hold one line for each concept in the slides: Foundations,
RAG, Evaluation, Agents, Multi-agent, MCP. They are for things I already know and only need
a reminder of.

- The folder name starts with `Overview`, such as `OverviewRag`. The page has no template
  sections. It is `##` groups, each with a table: `| Concept | In one line | Week |`.
- A concept gets a full note only when I ask for one, or when the capstone reaches it.
- When a concept gets a full note, its name in the overview table becomes a link to that note.
- A new week's slides add rows to the right overview page, or a new overview page for a new
  phase.

## Shape of a main note

```markdown
---
created: 2026-12-30
updated: 2026-12-30
---
# Topic name

## In one line
The idea in a sentence or two.

## How it works
Short steps, a table or a small diagram. Use ### headings for parts.

## In my project
Where it lives in the workbench, with links to the code.

## What I got wrong
| I thought | Actually |
|---|---|

## Check yourself
1. A question?

   > The answer, as a quote. The page hides it until it is clicked.

## Source
Course week, slide or file.
```

A section with nothing to say is left out. "What I got wrong" is added only when I say I had
something wrong. It is never guessed from how I worded a question.

## Adding to the notes

1. Find the topic in `topics.md`, or add a folder and a row for a new one. For a new topic,
   also turn its name in the overview page into a link to the new note.
2. Put the content in the right section of the main note. Change its `updated` date.
3. Rebuild from the repo root:

   ```
   .venv\Scripts\python.exe Notes\tools\build_notes.py
   ```
