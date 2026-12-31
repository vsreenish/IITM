"""question_helper.py — draft golden-set questions, and their answers, from chosen sections.

A draft is a question, a drafted ideal answer, where the answer lives, and the
sentence that supports it. A draft is not part of the golden set. It waits in a
file of its own until a person opens it on the Golden set screen, checks it
against the source, changes what needs changing, and saves it.

This file, top to bottom:

    1. The shape of one draft
    2. How many drafts of each difficulty to ask for
    3. Way 1 of drafting: the offline stand-in (free, repeatable, crude)
    4. Way 2 of drafting: ask a model, then check its work
    5. Keeping the drafts in a file until they are used
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from src.eval.golden import DIFFICULTIES, appears_in, document_ids, plain
from src.pipeline.calls import CallRecorder
from src.workbench.text import SENTENCE_END

STAND_IN = "stand-in"


# ─── 1. The shape of one draft ──────────────────────────────────────────────

class Draft(BaseModel):
    question: str
    ideal_answer: str
    sources: list[str]              # for example ["hr-leave-policy#1"]
    evidence: list[str]             # the supporting sentences, copied from the sources
    difficulty: Literal["easy", "medium", "hard"]
    behaviour: Literal["answer", "refuse", "escalate"] = "answer"
    made_by: str                    # "stand-in" or the name of a model
    quote_check: Literal["found", "not found", "none"]
    saved_as: str = ""              # the id it was given in the golden set, once it is saved


def check_the_quotes(evidence: list[str], cited_passages: list[str]) -> str:
    """Are the supporting sentences really in the sources, word for word?

        "found"       every sentence is in one of the cited passages
        "not found"   at least one is not: the model made it up, or changed it
        "none"        there are no supporting sentences to check
    """
    if not evidence:
        return "none"

    for sentence in evidence:
        in_a_passage = any(appears_in(sentence, passage) for passage in cited_passages)
        if not in_a_passage:
            return "not found"
    return "found"


# ─── 2. How many drafts of each difficulty ──────────────────────────────────

def share_out(how_many: int, difficulties: list[str]) -> dict[str, int]:
    """Share the drafts between the difficulties asked for, one at a time in turn.

        share_out(5, ["easy", "medium", "hard"])  →  {"easy": 2, "medium": 2, "hard": 1}
    """
    wanted = {}
    for difficulty in DIFFICULTIES:             # always in the order easy, medium, hard
        if difficulty in difficulties:
            wanted[difficulty] = 0

    given_out = 0
    while wanted and given_out < how_many:
        for difficulty in wanted:
            if given_out < how_many:
                wanted[difficulty] += 1
                given_out += 1

    return wanted


# ─── 3. Way 1: the offline stand-in ─────────────────────────────────────────

def draft_offline(passages: dict[str, str], how_many: int = 3) -> list[Draft]:
    """Turn sentences that state a number into fill-the-gap questions.

    `passages` maps a reference ("hr-leave-policy#1") to its text.
    Good enough to prove that drafting, opening and saving work together.
    Not a source of questions worth keeping. Every stand-in draft is easy.
    """
    # Step 1: every sentence with a number in it becomes one draft.
    drafts_per_passage: dict[str, list[Draft]] = {}

    for ref, passage in passages.items():
        for sentence in sentences_of(passage):
            has_a_number = re.search(r"\d", sentence)
            if not has_a_number or len(sentence) > 240:
                continue

            with_a_gap = re.sub(r"\d[\d,.:]*", "___", sentence, count=1)
            draft = Draft(
                question=f"Fill the gap: {with_a_gap}",
                ideal_answer=sentence,
                sources=[ref],
                evidence=[sentence],
                difficulty="easy",
                made_by=STAND_IN,
                quote_check="found",
            )
            drafts_per_passage.setdefault(ref, []).append(draft)

    # Step 2: take one from each passage in turn, so the picks are spread
    # across the passages instead of all coming from the first.
    picked: list[Draft] = []
    waiting_lists = list(drafts_per_passage.values())

    while len(picked) < how_many and any(waiting_lists):
        for waiting in waiting_lists:
            if waiting and len(picked) < how_many:
                picked.append(waiting.pop(0))

    return picked


def sentences_of(passage: str) -> list[str]:
    """The sentences of a passage, leaving out its headings and table rows."""
    body_lines = []
    for line in passage.splitlines():
        is_heading_or_table_row = line.lstrip().startswith(("#", "|"))
        if not is_heading_or_table_row:
            body_lines.append(line)
    body = "\n".join(body_lines)

    sentence_end_or_blank_line = SENTENCE_END.pattern + r"|\n\s*\n"
    pieces = re.split(sentence_end_or_blank_line, body)
    return [piece.strip() for piece in pieces if piece.strip()]


# ─── 4. Way 2: a live model ─────────────────────────────────────────────────

SYSTEM_PROMPT = """You help a person build a golden set: test questions, each with its correct answer,
for a company knowledge assistant.

You are given passages from the company's documents. Each passage has an id such as
"hr-leave-policy#3". The part before "#" names the document the passage comes from.

You write DRAFTS. A person checks every draft against the passages before using it.

Rules for every question:
- An employee could plausibly ask it, in their own words.
- Do not reuse the passage's distinctive wording. Ask the way someone who has not read it would.
- It asks for one definite thing (a number, a rule, a condition), not an opinion.
- It is not one of the questions listed under "Already written".

The three difficulties:
- "easy": passages from ONE document answer it completely.
- "medium": it needs facts from passages in TWO OR MORE different documents. No single document is enough.
  Its "sources" must list at least one passage from each of those documents.
- "hard": it sounds like something these documents should answer, but they do not fully answer it.
  A good assistant says so instead of guessing.

For an "easy" or "medium" draft:
- "ideal_answer": one to three sentences, using only facts stated in the passages, with the exact figure or condition.
- "sources": the ids of the passages that hold the answer.
- "evidence": the sentence or sentences that hold the answer, copied word for word from those passages.
- "behaviour": "answer".

For a "hard" draft:
- "ideal_answer": what a good reply looks like: what the documents do say, what they do not say,
  and who to ask if a passage names someone.
- "sources": the ids of the passages that come closest, or an empty list.
- "evidence": an empty list.
- "behaviour": "refuse" if the documents do not cover the topic, "escalate" if a person has to decide.

Return JSON: {"drafts": [{"question": str, "ideal_answer": str, "sources": [passage ids], "evidence": [str],
"difficulty": "easy" or "medium" or "hard", "behaviour": "answer" or "refuse" or "escalate"}]}"""


def build_prompt(passages: dict[str, str], difficulty: str, how_many: int,
                 already_written: list[str]) -> str:
    """The user message: how many drafts of which difficulty, what to avoid, and the passages."""
    request = f"Write {how_many} {difficulty} drafts."

    # A medium draft combines documents, so say which documents there are to combine.
    if difficulty == "medium":
        documents = ", ".join(sorted(document_ids(list(passages))))
        request += (f"\nThe passages come from these documents: {documents}. "
                    "Each draft must combine facts from two of them.")

    if already_written:
        listed = "\n".join(f"- {question}" for question in already_written)
    else:
        listed = "(none yet)"

    blocks = []
    for ref, text in passages.items():
        blocks.append(f'<passage id="{ref}">\n{text}\n</passage>')
    all_passages = "\n\n".join(blocks)

    return f"{request}\n\nAlready written:\n{listed}\n\n{all_passages}"


def draft_live(passages: dict[str, str], wanted: dict[str, int], client, recorder: CallRecorder,
               model: str, already_written: list[str] | None = None) -> list[Draft]:
    """Ask a model for drafts: one request for each difficulty wanted.

    `wanted` comes from share_out(), for example {"easy": 2, "medium": 2, "hard": 1}.
    `client` is a chat client (see src/pipeline/llm.py).

    Why one request for each difficulty: asked for a mix in one go, a model
    writes easy questions and labels some of them medium. Asked for medium ones
    only, it does combine documents. (Tried on 2026-12-26 with gpt-4o-mini and gpt-4o.)
    The price is that the passages are sent once for each difficulty.
    """
    questions_to_avoid = list(already_written or [])
    drafts: list[Draft] = []

    for difficulty, how_many in wanted.items():
        if how_many == 0:
            continue
        new_drafts = ask_for_drafts(passages, difficulty, how_many, client, recorder, model,
                                    questions_to_avoid)
        drafts += new_drafts
        # The next request is told about these too, so it does not repeat them.
        questions_to_avoid += [draft.question for draft in new_drafts]

    return drafts


def ask_for_drafts(passages: dict[str, str], difficulty: str, how_many: int, client,
                   recorder: CallRecorder, model: str,
                   questions_to_avoid: list[str]) -> list[Draft]:
    """One request to the model, and the checking of its reply.

    The reply is not trusted: a source the model was not given is dropped, a
    quote that is not in the passage is marked, and a question that is already
    written is left out.
    """
    # Step 1: ask the model. The call is timed, priced and recorded.
    def ask_the_model():
        prompt = build_prompt(passages, difficulty, how_many, questions_to_avoid)
        return client.chat(model, SYSTEM_PROMPT, prompt, json_mode=True, temperature=0.7)

    reply_text = recorder.call_model("draft", model, ask_the_model)

    # Step 2: read the reply as JSON.
    try:
        items = json.loads(reply_text).get("drafts", [])
    except (json.JSONDecodeError, AttributeError):
        raise ValueError("The model did not return the expected JSON. Try again.") from None
    if not isinstance(items, list):
        items = []

    # Step 3: keep what stands up to checking.
    questions_seen = {plain(question) for question in questions_to_avoid}
    drafts = []

    for item in items:
        draft = checked_draft(item, passages, model)
        if draft is None:
            continue
        if plain(draft.question) in questions_seen:
            continue
        questions_seen.add(plain(draft.question))
        drafts.append(draft)

    return drafts[:how_many]


def checked_draft(item, passages: dict[str, str], model: str) -> Draft | None:
    """One item of the model's reply as a Draft, or None if it cannot be used."""
    if not isinstance(item, dict):
        return None

    question = str(item.get("question", "")).strip()
    if not question:
        return None

    # Keep only the sources that were really offered to the model.
    sources = [ref for ref in as_list(item.get("sources")) if ref in passages]
    evidence = []
    for sentence in as_list(item.get("evidence")):
        if str(sentence).strip():
            evidence.append(str(sentence))

    if item.get("difficulty") == "hard":
        # A question the documents cannot fully answer. It may have no source at all.
        difficulty = "hard"
        behaviour = item.get("behaviour")
        if behaviour not in ("refuse", "escalate"):
            behaviour = "refuse"
    else:
        # A question to answer must say where its answer lives.
        if not sources:
            return None
        # Its difficulty follows the number of documents needed, whatever the model said.
        needs_two_documents = len(document_ids(sources)) > 1
        difficulty = "medium" if needs_two_documents else "easy"
        behaviour = "answer"

    cited_passages = [passages[ref] for ref in sources]

    return Draft(
        question=question,
        ideal_answer=str(item.get("ideal_answer", "")).strip(),
        sources=sources,
        evidence=evidence,
        difficulty=difficulty,
        behaviour=behaviour,
        made_by=model,
        quote_check=check_the_quotes(evidence, cited_passages),
    )


def as_list(value) -> list:
    """The value if it is a list, otherwise an empty list. A model's reply can hold anything."""
    if isinstance(value, list):
        return value
    return []


# ─── 5. Keeping the drafts until they are used ──────────────────────────────

class DraftSet(BaseModel):
    """The drafts of the last request, together with the request that made them.

    The request is kept so that the Question helper screen can show the same
    ticks again, and "Generate again" is one press.
    """
    sections: list[str] = []                        # the sections that were sent
    model: str = STAND_IN
    how_many: int = 5
    difficulties: list[str] = list(DIFFICULTIES)
    cost_usd: float = 0.0
    drafts: list[Draft] = []


def drafts_path(golden_path: str | Path) -> Path:
    """The drafts file sits beside the golden set it is for.

        data/golden_set_full.jsonl  →  data/golden_set_full_drafts.json
    """
    golden_path = Path(golden_path)
    return golden_path.with_name(golden_path.stem + "_drafts.json")


def load_drafts(path: str | Path) -> DraftSet:
    """The saved drafts, or an empty set if nothing has been drafted yet."""
    path = Path(path)
    if not path.exists():
        return DraftSet()
    return DraftSet(**json.loads(path.read_text(encoding="utf-8")))


def save_drafts(path: str | Path, draft_set: DraftSet) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    as_text = json.dumps(draft_set.model_dump(mode="json"), ensure_ascii=False, indent=2)
    path.write_text(as_text, encoding="utf-8")
