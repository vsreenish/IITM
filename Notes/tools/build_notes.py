"""build_notes.py — turn the Markdown notes into pages you can browse.

Every folder under Notes/ (except tools/) is one topic. Every .md file in a
topic folder is one page of that topic. The Markdown is the source. The .html
files are built from it and are never edited by hand.

    Step 1  read topics.md        the name, category and summary of each topic
    Step 2  read every note       its title, dates and kind of page
    Step 3  write each page       <note>.html beside <note>.md
    Step 4  write the code pages  a coloured copy of each code file a note links to
    Step 5  write index.html      the search page

Code is shown in colour in two places:

    a code block in a note        when it names its language, such as ```python
    a link to a code file         opens a coloured copy of the file in _code/.
                                  [judge.py](../../x/judge.py#judge_rubric) jumps
                                  to the line where judge_rubric is defined.

Run it from the repo root:

    .venv\\Scripts\\python.exe Notes\\tools\\build_notes.py

It needs two packages that are already in .venv: mistune (Markdown to HTML)
and pygments (colours for code).
"""
from __future__ import annotations

import datetime
import html
import json
import re
from pathlib import Path
from urllib.parse import unquote

import mistune
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name, get_lexer_for_filename
from pygments.util import ClassNotFound

NOTES = Path(__file__).resolve().parents[1]
REPO = NOTES.parent
TOPICS_FILE = NOTES / "topics.md"
CODE_FOLDER = NOTES / "_code"           # the coloured copies of code files (built)
NOT_TOPICS = {"tools"}                  # folders under Notes/ that hold no notes

# A link to a file of one of these kinds opens a coloured copy of the file.
CODE_KINDS = {".py", ".md", ".yaml", ".yml", ".json", ".toml", ".html", ".css", ".js", ".sql"}

# The kind of a page comes from the end of its file name. A file named after
# its folder (LlmJudge/LlmJudge.md) is the topic's main note. In a folder whose
# name starts with "Overview", the main note is an overview: one line per concept.
MAIN_KIND = "Note"
OVERVIEW_KIND = "Overview"
OTHER_KINDS = [                         # (file name ends with, label), in display order
    ("Comparison", "Comparison"),
    ("Steps", "Step by step"),
    ("Mindmap", "Mindmap"),
]



class NoteRenderer(mistune.HTMLRenderer):
    """Markdown to HTML, with one change: a code block that names its language is coloured."""

    def block_code(self, code: str, info: str | None = None) -> str:
        language = (info or "").strip().split(" ")[0]
        if not language:
            return super().block_code(code, info)
        try:
            lexer = get_lexer_by_name(language)
        except ClassNotFound:
            return super().block_code(code, info)
        return highlight(code, lexer, HtmlFormatter(cssclass="hl"))


markdown_to_html = mistune.create_markdown(renderer=NoteRenderer(escape=False),
                                           plugins=["table", "strikethrough"])


# ─── Step 1: read topics.md ─────────────────────────────────────────────────

def read_topics() -> dict[str, dict]:
    """One entry per row of the table in topics.md, keyed by folder name."""
    topics = {}
    for line in TOPICS_FILE.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        is_header_row = cells[0] == "Folder"
        is_rule_row = set(cells[0]) <= set("-: ")
        if len(cells) != 4 or is_header_row or is_rule_row:
            continue
        folder, category, name, summary = cells
        topics[folder] = {"category": category, "name": name, "summary": summary,
                          "order": len(topics)}
    return topics


# ─── Step 2: read every note ────────────────────────────────────────────────

def read_note(path: Path) -> dict:
    """The parts of one note: its title, dates, kind, and its text without the title."""
    source = path.read_text(encoding="utf-8")
    front_matter, body = split_front_matter(source)

    # The title is the first "# " heading. The page shows it in its own header.
    title = path.stem
    title_line = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    if title_line:
        title = title_line.group(1).strip()
        body = body.replace(title_line.group(0), "", 1)

    # The kind of page, and where it comes in the topic's list of pages.
    kind, rank = MAIN_KIND, 0
    is_main_note = path.stem == path.parent.name
    if is_main_note and path.stem.startswith("Overview"):
        kind = OVERVIEW_KIND
    if not is_main_note:
        rank = len(OTHER_KINDS) + 1
        for position, (ending, label) in enumerate(OTHER_KINDS):
            if path.stem.endswith(ending):
                kind, rank = label, position + 1

    created = front_matter.get("created", "")
    updated = front_matter.get("updated", created)

    # Plain words for the search box: the Markdown without its marks.
    search_text = re.sub(r"[`*#>|_]", " ", body)
    search_text = re.sub(r"\s+", " ", search_text).strip().lower()

    return {"path": path, "file": path.stem + ".html", "title": title, "kind": kind,
            "rank": rank, "created": created, "updated": updated,
            "body": body, "text": search_text}


def split_front_matter(source: str) -> tuple[dict, str]:
    """The lines between the two --- lines at the top hold "key: value" pairs."""
    values = {}
    if source.startswith("---"):
        top, _, source = source[3:].partition("\n---")
        for line in top.splitlines():
            key, colon, value = line.partition(":")
            if colon:
                values[key.strip()] = value.strip()
    return values, source


def read_all_topics() -> tuple[list[dict], list[str]]:
    """Every topic folder with its notes, in topics.md order, and the categories in order."""
    listed = read_topics()
    topics = []

    for folder in sorted(NOTES.iterdir()):
        is_topic_folder = (folder.is_dir() and folder.name not in NOT_TOPICS
                           and not folder.name.startswith((".", "_")))
        if not is_topic_folder:
            continue
        notes = [read_note(path) for path in folder.glob("*.md")]
        if not notes:
            continue
        notes.sort(key=lambda note: (note["rank"], note["file"]))

        details = listed.get(folder.name)
        if details is None:
            print(f"note: {folder.name}/ is not in topics.md - listed under Uncategorized")
            details = {"category": "Uncategorized", "name": folder.name, "summary": "",
                       "order": 10_000}

        topics.append({
            "folder": folder.name, **details, "notes": notes,
            "created": min((note["created"] for note in notes if note["created"]), default=""),
            "updated": max((note["updated"] for note in notes), default=""),
        })

    for folder_name in listed.keys() - {topic["folder"] for topic in topics}:
        print(f"note: topics.md lists {folder_name} but that folder has no notes")

    topics.sort(key=lambda topic: topic["order"])
    categories = []
    for topic in topics:
        if topic["category"] not in categories:
            categories.append(topic["category"])
    return topics, categories


# ─── Step 3: write each page ────────────────────────────────────────────────

def write_page(note: dict, topic: dict, all_note_files: set[Path],
               linked_code_files: set[Path]) -> None:
    content = markdown_to_html(note["body"])
    content = point_links_at_pages(content, note["path"], all_note_files, linked_code_files)
    content = content.replace("<table>", '<div class="wrap"><table>')
    content = content.replace("</table>", "</table></div>")
    content = list_named_items(content)
    content = wrap_sections(content)

    dates = note["created"]
    if note["updated"] != note["created"]:
        dates += f" · updated {note['updated']}"

    # Links to the topic's other pages, when it has more than one.
    other_pages = ""
    if len(topic["notes"]) > 1:
        links = []
        for page in topic["notes"]:
            if page is note:
                links.append(f'<span class="here">{html.escape(page["kind"])}</span>')
            else:
                links.append(f'<a href="{page["file"]}" title="{html.escape(page["title"])}">'
                             f'{html.escape(page["kind"])}</a>')
        other_pages = f'\n  <div class="related">In this topic: {" ".join(links)}</div>'

    source_name = note["path"].name
    page = f"""<!doctype html>
<!-- Built by tools/build_notes.py from {source_name}. Edit the .md file, then rebuild. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(note["title"])}</title>
<style>
{PAGE_CSS}</style>
</head>
<body>
<main class="{note["kind"].lower().replace(" ", "-")}">
  <div class="eyebrow"><a class="home" href="../index.html">← IITM Notes</a> · {html.escape(topic["category"])} · {dates}</div>
  <h1>{html.escape(note["title"])}</h1>{other_pages}
{content}
  <footer>Built from <code>{source_name}</code>. Edit that file, then run <code>tools/build_notes.py</code>.</footer>
</main>
</body>
</html>
"""
    out_path = note["path"].with_suffix(".html")
    out_path.write_text(page, encoding="utf-8", newline="\n")


def point_links_at_pages(content: str, note_file: Path, all_note_files: set[Path],
                         linked_code_files: set[Path]) -> str:
    """Two kinds of link are changed, so that they open a page and not a raw file.

        a link to another note's .md file    becomes a link to that note's .html page
        a link to a code file                becomes a link to its coloured copy in _code/,
                                             at the line where the name after # is defined

    Each code file that is linked to is added to linked_code_files, for step 4.
    """
    def swap(match: re.Match) -> str:
        target = match.group(1)
        file_part, _, name = target.partition("#")
        is_web_link = "://" in target
        if is_web_link or not file_part:
            return match.group(0)

        linked_file = (note_file.parent / unquote(file_part)).resolve()

        if linked_file in all_note_files:
            target = file_part[:-len(".md")] + ".html"
            if name:
                target += "#" + name

        elif is_code_file(linked_file):
            linked_code_files.add(linked_file)
            target = f"../{CODE_FOLDER.name}/{code_page_name(linked_file)}"
            if name:
                line = line_where_defined(linked_file, name)
                if line is None:
                    print(f"note: {note_file.name} links to {linked_file.name}#{name}, "
                          f"but {name} is not defined in that file")
                else:
                    target += f"#L-{line}"

        return f'href="{target}"'

    return re.sub(r'href="([^"]+)"', swap, content)


def is_code_file(path: Path) -> bool:
    """A file in this repo, outside Notes/, of a kind that is shown as code."""
    return (path.is_file() and path.suffix in CODE_KINDS
            and REPO in path.parents and NOTES not in path.parents)


def code_page_name(code_file: Path) -> str:
    """Capstone/eka/src/eval/judge.py  becomes  Capstone__eka__src__eval__judge.py.html"""
    return "__".join(code_file.relative_to(REPO).parts) + ".html"


def line_where_defined(code_file: Path, name: str) -> int | None:
    """The number of the line that defines a function, a class or a top-level name."""
    a_function_or_class = rf"\s*(async\s+def|def|class)\s+{re.escape(name)}\b"
    a_top_level_name = rf"{re.escape(name)}\s*[:=]"
    lines = code_file.read_text(encoding="utf-8", errors="replace").splitlines()
    for number, line in enumerate(lines, start=1):
        if re.match(a_function_or_class, line) or re.match(a_top_level_name, line):
            return number
    return None


def list_named_items(content: str) -> str:
    """In a table cell that names several items in bold, start each item on its own line.

    "**Unit:** one tool. **Integration:** the loop." becomes two lines in the cell.
    """
    def one_cell(cell: re.Match) -> str:
        text = cell.group(0)
        if text.count("<strong>") < 2:
            return text
        return re.sub(r"(?<=[.;]) <strong>", "<br><strong>", text)

    return re.sub(r"<td.*?</td>", one_cell, content, flags=re.DOTALL)


def wrap_sections(content: str) -> str:
    """Put each "## Heading" and what follows it in its own <section>, so it can be styled.

    "## What I got wrong" becomes <section id="what-i-got-wrong">, and so on.
    In "Check yourself", each answer (written as a > quote) is hidden until clicked.
    """
    wrapped = []
    for part in re.split(r"(?=<h2>)", content):
        heading = re.match(r"<h2>(.*?)</h2>", part)
        if heading is None:
            wrapped.append(part)            # anything before the first heading
            continue
        heading_text = re.sub(r"<[^>]+>", "", heading.group(1))
        section_id = re.sub(r"[^a-z0-9]+", "-", heading_text.lower()).strip("-")
        if section_id == "check-yourself":
            part = re.sub(r"<blockquote>(.*?)</blockquote>",
                          r"<details><summary>Show answer</summary>\1</details>",
                          part, flags=re.DOTALL)
        wrapped.append(f'<section id="{section_id}">\n{part}</section>\n')
    return "".join(wrapped)


# ─── Step 4: write the code pages ───────────────────────────────────────────

def write_code_page(code_file: Path) -> None:
    """A coloured copy of one code file, with line numbers."""
    source = code_file.read_text(encoding="utf-8", errors="replace")

    # stripnl=False keeps blank lines at the top, so the line numbers match the file.
    try:
        lexer = get_lexer_for_filename(code_file.name, stripnl=False)
    except ClassNotFound:
        lexer = TextLexer(stripnl=False)
    # linespans gives every line an id (L-1, L-2, ...) that a link can jump to.
    coloured = highlight(source, lexer, HtmlFormatter(cssclass="hl", linenos="table", linespans="L"))

    path_in_repo = code_file.relative_to(REPO).as_posix()
    today = datetime.date.today().isoformat()
    page = f"""<!doctype html>
<!-- Built by tools/build_notes.py from {path_in_repo}. A copy; do not edit this file. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(code_file.name)}</title>
<style>
{CODE_PAGE_CSS}</style>
</head>
<body>
<main>
  <div class="eyebrow"><a class="home" href="../index.html">← IITM Notes</a> · Code</div>
  <h1>{html.escape(code_file.name)}</h1>
  <p class="lede"><code>{html.escape(path_in_repo)}</code> · a copy made on {today}, when the notes were last built.</p>
  <div class="wrap">
{coloured}  </div>
</main>
</body>
</html>
"""
    (CODE_FOLDER / code_page_name(code_file)).write_text(page, encoding="utf-8", newline="\n")


def write_code_pages(linked_code_files: set[Path]) -> None:
    """Start from an empty _code/ folder, so a page nobody links to any more is not left behind."""
    CODE_FOLDER.mkdir(exist_ok=True)
    for old_page in CODE_FOLDER.glob("*.html"):
        old_page.unlink()
    for code_file in sorted(linked_code_files):
        write_code_page(code_file)


# ─── Step 5: write index.html ───────────────────────────────────────────────

def write_index(topics: list[dict], categories: list[str]) -> None:
    page_count = sum(len(topic["notes"]) for topic in topics)
    latest = max((topic["updated"] for topic in topics), default="")

    # What the search page needs to know, handed to its script as JSON.
    data = {"cats": categories, "topics": []}
    for topic in topics:
        data["topics"].append({
            "folder": topic["folder"], "category": topic["category"], "name": topic["name"],
            "summary": topic["summary"], "created": topic["created"], "updated": topic["updated"],
            "pages": [{"file": note["file"], "title": note["title"], "kind": note["kind"],
                       "text": note["text"]} for note in topic["notes"]],
        })
    data_as_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    page = f"""<!doctype html>
<!-- Built by tools/build_notes.py. Edit topics.md or the notes, then rebuild; do not edit this file. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>IITM Notes</title>
<style>
{INDEX_CSS}</style>
</head>
<body>
<main>
  <div class="eyebrow">IITM · Agentic AI course</div>
  <h1>IITM Notes</h1>
  <p class="lede">{len(topics)} topics · {page_count} pages · latest update {html.escape(latest)}</p>

  <div class="bar">
    <input class="search" id="q" type="search" placeholder="Search every note  ( / )" autocomplete="off" aria-label="Search notes">
    <div class="seg" role="group" aria-label="View">
      <button type="button" data-view="cat">By category</button>
      <button type="button" data-view="recent">Recently updated</button>
    </div>
  </div>
  <p class="count" id="count" aria-live="polite"></p>
  <div id="out"></div>

  <footer>Topic names, categories and summaries come from <code>topics.md</code> in this folder. Rebuild with <code>tools/build_notes.py</code>.</footer>
</main>
<script type="application/json" id="notes-data">{data_as_json}</script>
<script>
{INDEX_JS}</script>
</body>
</html>
"""
    (NOTES / "index.html").write_text(page, encoding="utf-8", newline="\n")


# ─── How the pages look ─────────────────────────────────────────────────────
# The same colours, font, tables and cards as the EKA workbench
# (Capstone/eka/web/static/style.css). The workbench has one look, a light one, so the
# notes have one look too.

# The colours of code.
CODE_COLOURS = HtmlFormatter(style="default", cssclass="hl").get_style_defs(".hl") + "\n"

COLOURS = CODE_COLOURS + r"""  :root {
    --ground: #f4f2f9; --panel: #ffffff; --soft: #f5f3fa; --row-hover: #faf9fd;
    --ink: #1d1a2b; --muted: #635d78;
    --rule: #e7e3f0; --rule-strong: #d4cee3; --mono-bg: #f1eef7;
    --accent: #6d28d9; --accent-dark: #5b21b6; --accent-soft: #f1eafe; --accent-ring: rgb(109 40 217 / 0.18);
    --warn: #6d5000; --warn-soft: #fff5d9; --hit: #fff5d9; --hit-rule: #d9a400;
    --badge-bg: #eeebf4; --badge-ink: #4d4763;
    --radius-box: 10px; --radius-card: 16px;
    --shadow: 0 1px 2px rgb(16 24 40 / 0.05), 0 6px 20px rgb(16 24 40 / 0.05);
    --c1: #6d28d9; --c2: #0e7676; --c3: #b4432a; --c4: #1f5fa9; --c5: #9b2c6f; --c6: #7a6200;
  }
  * { box-sizing: border-box; }
  body { background: var(--ground); color: var(--ink); font: 15px/1.55 "Inter", "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif; margin: 0; -webkit-font-smoothing: antialiased; }
  h1 { font-size: 28px; font-weight: 700; line-height: 1.2; letter-spacing: -0.02em; margin: 0.25rem 0 0; }
  .eyebrow { font-size: 12px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--muted); }
  .eyebrow a.home { color: inherit; text-decoration: none; }
  .eyebrow a.home { color: var(--accent); }
  .eyebrow a.home:hover { text-decoration: underline; }
  code, pre { font-family: ui-monospace, "Cascadia Mono", Consolas, monospace; font-size: 0.86em; }
  pre code { font-size: 1em; }
  pre { line-height: 1.5; }
  .hl { background: transparent; }
  footer { margin-top: 2.5rem; color: var(--muted); font-size: 0.8rem; }
"""

PAGE_CSS = COLOURS + r"""  main { max-width: 54rem; margin: 0 auto; padding: 2.25rem 1.25rem 4rem; }
  a { color: var(--accent); text-underline-offset: 2px; }
  a:hover { color: var(--accent-dark); }
  .related { margin: 0.7rem 0 0; font-size: 0.82rem; color: var(--muted); display: flex; flex-wrap: wrap; gap: 0.35rem 0.6rem; align-items: baseline; }
  .related a, .related .here { color: var(--badge-ink); text-decoration: none; border: 1px solid transparent; border-radius: 999px; padding: 0.1rem 0.65rem; background: var(--badge-bg); font-weight: 600; }
  .related a:hover { border-color: var(--rule-strong); }
  .related .here { background: var(--accent-soft); color: var(--accent-dark); }

  section { margin-top: 2rem; }
  h2 { font-size: 20px; font-weight: 650; letter-spacing: -0.01em; margin: 0 0 0.6rem; }
  h3 { font-size: 16px; font-weight: 650; margin: 1.5rem 0 0.4rem; }
  p, ul, ol { max-width: 72ch; margin: 0.6rem 0; }
  li { margin: 0.25rem 0; }
  :not(pre) > code { background: var(--mono-bg); padding: 0.08em 0.35em; border-radius: 5px; overflow-wrap: anywhere; }
  pre { background: var(--panel); border: 1px solid var(--rule); border-radius: var(--radius-box); padding: 0.7rem 0.9rem; overflow-x: auto; line-height: 1.45; }

  /* A table is a white card with a quiet heading row, as in the workbench. */
  .wrap { overflow-x: auto; margin: 0.9rem 0; border-radius: var(--radius-card); background: var(--panel); box-shadow: var(--shadow); }
  table { border-collapse: collapse; width: 100%; font-size: 14px; }
  th { text-align: left; font-size: 12.5px; font-weight: 600; white-space: nowrap; color: var(--muted); background: var(--soft); padding: 8px 14px; }
  td { vertical-align: top; padding: 9px 14px; border-top: 1px solid var(--rule); }
  tr:hover > td { background: var(--row-hover); }

  /* An overview page: concept, one line, week. */
  .overview > p { color: var(--muted); }
  td strong { color: var(--accent-dark); font-weight: 650; }
  .overview td:first-child { font-weight: 600; width: 24%; }
  .overview td:last-child, .overview th:last-child { white-space: nowrap; width: 4.5rem; }

  /* The sections that every note has. */
  #in-one-line p { font-size: 1.15rem; line-height: 1.45; }
  #what-i-got-wrong th { background: var(--warn-soft); color: var(--warn); }
  #what-i-got-wrong td:first-child { color: var(--muted); width: 42%; }
  #source { color: var(--muted); font-size: 0.9rem; }
  details { margin: 0.4rem 0 0.9rem; padding: 0.1rem 0 0.1rem 0.8rem; border-left: 3px solid var(--accent); }
  summary { cursor: pointer; color: var(--accent); font-size: 13px; font-weight: 600; }
  details p { margin: 0.4rem 0; }
  blockquote { margin: 0.8rem 0; padding: 0.1rem 0 0.1rem 0.9rem; border-left: 3px solid var(--rule-strong); color: var(--muted); }
"""

CODE_PAGE_CSS = COLOURS + r"""  main { max-width: 76rem; margin: 0 auto; padding: 2.25rem 1.25rem 4rem; }
  .lede { color: var(--muted); margin: 0.4rem 0 0; }
  .lede code { background: var(--mono-bg); padding: 0.08em 0.35em; border-radius: 5px; }
  .wrap { overflow-x: auto; margin-top: 1.25rem; border-radius: var(--radius-card); background: var(--panel); box-shadow: var(--shadow); }
  .hltable { border-collapse: collapse; width: 100%; }
  .hltable td { vertical-align: top; padding: 0; }
  .hltable pre { margin: 0; padding: 0.8rem 0; }
  td.linenos { text-align: right; user-select: none; border-right: 1px solid var(--rule); }
  td.linenos .normal { color: var(--muted); background: transparent; padding: 0 0.7rem; }
  td.code { width: 100%; padding-left: 0.9rem; }
  /* The line a link jumped to. */
  span[id^="L-"] { scroll-margin-top: 5rem; }
  span[id^="L-"]:target { background: var(--hit); box-shadow: 0 0 0 2px var(--hit); border-radius: 2px; }
"""

INDEX_CSS = COLOURS + r"""  main { max-width: 72rem; margin: 0 auto; padding: 2rem 16px 4rem; }
  .lede { color: var(--muted); margin: 0.35rem 0 0; }
  .bar { display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; margin: 1.4rem 0 0.4rem; }
  .search { flex: 1 1 16rem; min-width: 0; font: inherit; color: var(--ink); background: var(--panel); border: 1px solid var(--rule-strong); border-radius: var(--radius-box); padding: 0.5rem 0.75rem; }
  .search:focus { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-ring); }
  .seg { display: inline-flex; border: 1px solid var(--rule-strong); border-radius: 999px; overflow: hidden; }
  .seg button { font: inherit; font-size: 0.85rem; color: var(--muted); background: var(--panel); border: 0; padding: 0.45rem 0.8rem; cursor: pointer; }
  .seg button + button { border-left: 1px solid var(--rule-strong); }
  .seg button[aria-pressed="true"] { color: var(--accent-dark); font-weight: 600; background: var(--accent-soft); }
  .count { color: var(--muted); font-size: 0.82rem; min-height: 1.2em; margin: 0 0 0.6rem; }
  section { margin: 1.6rem 0 0; }
  h2 { font-size: 16px; font-weight: 650; margin: 0 0 0.6rem; display: flex; align-items: baseline; gap: 0.5rem; }
  h2 .n { color: var(--muted); font-weight: 400; font-size: 0.85rem; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 20rem), 1fr)); gap: 0.8rem; }
  .card { background: var(--panel); border-radius: var(--radius-card); box-shadow: var(--shadow); padding: 1rem 1.1rem; display: flex; flex-direction: column; gap: 0.45rem; min-width: 0; }
  .card h3 { margin: 0; font-size: 1rem; line-height: 1.25; }
  .card h3 a { color: var(--ink); text-decoration: none; }
  .card h3 a:hover { color: var(--accent); }
  .meta { display: flex; flex-wrap: wrap; gap: 0.2rem 0.6rem; font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }
  .meta .cat { color: var(--card-colour); font-weight: 600; }
  .sum { margin: 0; color: var(--muted); }
  .pages { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-top: auto; padding-top: 0.2rem; }
  .chip { font-size: 12px; font-weight: 600; color: var(--badge-ink); text-decoration: none; border: 1px solid transparent; border-radius: 999px; padding: 1px 9px; background: var(--badge-bg); }
  .chip:hover { background: var(--accent-soft); color: var(--accent-dark); }
  .chip.hit { background: var(--hit); border-color: var(--hit-rule); }
  .empty { color: var(--muted); padding: 2rem 0; }
"""

INDEX_JS = r"""(function () {
  var data = JSON.parse(document.getElementById('notes-data').textContent);
  var out = document.getElementById('out');
  var q = document.getElementById('q');
  var count = document.getElementById('count');
  var viewBtns = document.querySelectorAll('.seg button');
  var view = 'cat';
  try { view = localStorage.getItem('iitm-notes-view') || 'cat'; } catch (e) {}

  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }

  function card(t, terms, showCat) {
    var c = el('article', 'card');
    c.style.setProperty('--card-colour', 'var(--c' + (data.cats.indexOf(t.category) % 6 + 1) + ')');
    var h = el('h3'); var a = el('a', null, t.name); a.href = t.folder + '/' + t.pages[0].file; h.appendChild(a); c.appendChild(h);
    var m = el('div', 'meta');
    if (showCat) m.appendChild(el('span', 'cat', t.category));
    m.appendChild(el('span', null, t.created === t.updated ? t.created : t.created + ' · updated ' + t.updated));
    c.appendChild(m);
    if (t.summary) c.appendChild(el('p', 'sum', t.summary));
    var p = el('div', 'pages');
    t.pages.forEach(function (pg) {
      var ch = el('a', 'chip', pg.kind); ch.href = t.folder + '/' + pg.file; ch.title = pg.title;
      if (terms.length && terms.every(function (w) { return pg.text.indexOf(w) >= 0; })) ch.classList.add('hit');
      p.appendChild(ch);
    });
    c.appendChild(p);
    return c;
  }

  function matches(t, terms) {
    if (!terms.length) return true;
    var hay = (t.name + ' ' + t.summary + ' ' + t.category + ' ' + t.folder).toLowerCase() + ' ' + t.pages.map(function (p) { return p.title.toLowerCase() + ' ' + p.text; }).join(' ');
    return terms.every(function (w) { return hay.indexOf(w) >= 0; });
  }

  function render() {
    var terms = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    var shown = data.topics.filter(function (t) { return matches(t, terms); });
    out.innerHTML = '';
    viewBtns.forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.view === view)); });
    count.textContent = terms.length ? shown.length + ' of ' + data.topics.length + ' topics match · highlighted pages contain every word' : '';
    if (!shown.length) { out.appendChild(el('p', 'empty', 'No note matches “' + q.value.trim() + '”.')); return; }
    if (view === 'recent') {
      var s = el('section'); var g = el('div', 'grid');
      shown.slice().sort(function (a, b) { return b.updated.localeCompare(a.updated); }).forEach(function (t) { g.appendChild(card(t, terms, true)); });
      s.appendChild(g); out.appendChild(s);
      return;
    }
    data.cats.forEach(function (cat) {
      var ts = shown.filter(function (t) { return t.category === cat; });
      if (!ts.length) return;
      var s = el('section'); var h = el('h2', null, cat); h.appendChild(el('span', 'n', String(ts.length))); s.appendChild(h);
      var g = el('div', 'grid'); ts.forEach(function (t) { g.appendChild(card(t, terms, false)); });
      s.appendChild(g); out.appendChild(s);
    });
  }

  viewBtns.forEach(function (b) {
    b.addEventListener('click', function () {
      view = b.dataset.view;
      try { localStorage.setItem('iitm-notes-view', view); } catch (e) {}
      render();
    });
  });
  q.addEventListener('input', render);
  document.addEventListener('keydown', function (e) {
    if (e.key === '/' && document.activeElement !== q) { e.preventDefault(); q.focus(); }
    else if (e.key === 'Escape' && document.activeElement === q) { q.value = ''; render(); }
  });
  render();
})();
"""


# ─── Run the five steps ─────────────────────────────────────────────────────

def build() -> None:
    topics, categories = read_all_topics()

    all_note_files = {note["path"].resolve() for topic in topics for note in topic["notes"]}
    linked_code_files: set[Path] = set()        # filled in as the pages are written
    for topic in topics:
        for note in topic["notes"]:
            write_page(note, topic, all_note_files, linked_code_files)

    write_code_pages(linked_code_files)
    write_index(topics, categories)

    page_count = sum(len(topic["notes"]) for topic in topics)
    print(f"built {page_count} pages in {len(topics)} topics, "
          f"{len(linked_code_files)} code pages, and index.html")


if __name__ == "__main__":
    build()
