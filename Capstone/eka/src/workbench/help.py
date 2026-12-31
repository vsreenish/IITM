"""help.py — the text behind every "?" on screen.

The explanations are Markdown files under docs/help/, so they can be edited
without touching any code. One entry looks like this:

    ## chunk.fixed — Fixed-size chunking
    > One line, shown when the pointer rests on the "?".

    The full card, shown only when the "?" is clicked.

    *Source: Week 6*

The first word after "##" is the entry's key. These keys are used:

    stage.<stage>                  one of the six pipeline stages
    <stage>.<method>               a method, e.g. chunk.fixed
    <stage>.<method>.<setting>     one of its settings, e.g. chunk.fixed.size
    metric.<kpi>                   a KPI or supporting number
    concept.<name>                 an idea, e.g. concept.golden-set
    golden.<field>                 a field of the Golden set screen
    helper.<field>                 a field of the Question helper screen
    corpus.<rule>                  a Milestone 1 corpus requirement

A test fails if anything shown on screen has no entry, so nothing can be added
unexplained.
"""
from __future__ import annotations

import re
from pathlib import Path

from pydantic import BaseModel

from src.eval.kpi import ALL_NUMBERS
from src.workbench.menu import ALL_METHODS, STAGES

HELP_FOLDER = Path(__file__).resolve().parents[2] / "docs" / "help"

# Every method's card has these five parts, each starting with its name in bold.
CARD_PARTS = ("What it is", "When to use it", "When not to", "What to watch", "At your size")

CONCEPTS = ("run", "offline-mode", "decision", "golden-set", "one-change", "question-helper",
            "embedding-cache", "built-or-reused")
CORPUS_RULES = ("documents", "words", "topics")
GOLDEN_FIELDS = ("question", "sources", "ideal_answer", "difficulty", "behaviour", "evidence",
                 "tags", "checks", "coverage", "kind", "word_overlap", "source_has_table")
HELPER_FIELDS = ("sections", "model", "drafts")

ENTRY_HEADING = re.compile(r"^## +(\S+) +— +(.+?)\s*$", re.MULTILINE)   # "## key — Title"
SOURCE_LINE = re.compile(r"^\*Source: *(.+?)\*\s*$", re.MULTILINE)      # "*Source: Week 6*"


class HelpEntry(BaseModel):
    key: str
    title: str
    short: str          # the one line for hovering
    body: str           # the rest of the card, as Markdown
    source: str         # where in the course it comes from

    @property
    def card(self) -> str:
        """The whole pop-up as Markdown: the one-liner, the body, then the source."""
        parts = [f"*{self.short}*"]
        if self.body:
            parts.append(self.body)
        if self.source:
            parts.append(f"*Source: {self.source}*")
        return "\n\n".join(parts)


# ─── Reading the help files ─────────────────────────────────────────────────

def load_help(help_folder: str | Path = HELP_FOLDER) -> dict[str, HelpEntry]:
    """Every entry of every file in the folder, by key. A key used twice is an error."""
    entries: dict[str, HelpEntry] = {}

    for path in sorted(Path(help_folder).glob("*.md")):
        file_text = path.read_text(encoding="utf-8")
        for entry in parse_help(file_text):
            if entry.key in entries:
                raise ValueError(f"Duplicate help entry '{entry.key}' (second copy in {path.name})")
            entries[entry.key] = entry

    return entries


def parse_help(file_text: str) -> list[HelpEntry]:
    """Split the text of one help file into its entries."""
    headings = list(ENTRY_HEADING.finditer(file_text))
    entries = []

    for number, heading in enumerate(headings):
        # An entry's text runs from its heading to the next heading, or to the end.
        is_last = number == len(headings) - 1
        text_end = len(file_text) if is_last else headings[number + 1].start()
        entry_text = file_text[heading.end():text_end]

        # Step 1: take out the "*Source: ...*" line.
        source = ""
        source_line = SOURCE_LINE.search(entry_text)
        if source_line:
            source = source_line.group(1)
            entry_text = entry_text[:source_line.start()] + entry_text[source_line.end():]

        # Step 2: the lines that start with ">" are the one-liner.
        lines = entry_text.strip().splitlines()
        short_lines = []
        while lines and lines[0].startswith(">"):
            first_line = lines.pop(0)
            short_lines.append(first_line.lstrip("> ").strip())

        # Step 3: whatever is left is the body of the card.
        entries.append(HelpEntry(
            key=heading.group(1),
            title=heading.group(2),
            short=" ".join(short_lines),
            body="\n".join(lines).strip(),
            source=source,
        ))

    return entries


# ─── What must be explained ─────────────────────────────────────────────────

def required_keys() -> list[str]:
    """The key of every help entry the screens rely on."""
    keys = []

    for stage in STAGES:
        keys.append(f"stage.{stage}")

    for method in ALL_METHODS:
        keys.append(method.key)
        for setting_name in method.settings_class.model_fields:
            keys.append(f"{method.key}.{setting_name}")

    for kpi in ALL_NUMBERS:
        keys.append(f"metric.{kpi.key}")

    keys += [f"concept.{name}" for name in CONCEPTS]
    keys += [f"golden.{name}" for name in GOLDEN_FIELDS]
    keys += [f"helper.{name}" for name in HELPER_FIELDS]
    keys += [f"corpus.{name}" for name in CORPUS_RULES]
    return keys
