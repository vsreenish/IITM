"""kpi.py — the eight KPIs of a run, and how they are written.

The numbers are worked out from the run's question results. They are written
the way the course's weekly KPI snapshot writes them (Week 6 deck, Milestone 2
guide section 8, Week 11 notebook):

    | KPI               | Value          | How measured                   | Notes              |
    | Task success rate | 16 / 20 (80%)  | gpt-4o judge vs ideal answer   | Not successful: q07 |

A number that cannot exist yet (tool success before there are any tools) is
None. It is shown as N/A with the week the capability arrives, never as zero.

This file, top to bottom:

    1. The list of KPIs
    2. Working the numbers out
    3. Writing one number as text
    4. The snapshot table: value, how measured, notes
"""
from __future__ import annotations

from dataclasses import dataclass

from src.eval.metrics import percentile
from src.workbench.records import QuestionResult, RunManifest, RunRecord


# ─── 1. The list of KPIs ────────────────────────────────────────────────────

@dataclass(frozen=True)
class Kpi:
    key: str
    label: str
    kind: str                  # how to write it: "rate", "usd", "ms" or "number"
    higher_is_better: bool


# The course's eight KPIs. Latency is one KPI with two numbers, P50 and P95.
KPIS = [
    Kpi("task_success_rate",      "Task success rate",             "rate", True),
    Kpi("grounded_response_rate", "Grounded response rate",        "rate", True),
    Kpi("hallucination_rate",     "Hallucination rate",            "rate", False),
    Kpi("retrieval_hit_rate",     "Retrieval hit rate (document)", "rate", True),
    Kpi("tool_success_rate",      "Tool success rate",             "rate", True),
    Kpi("cost_per_query_usd",     "Cost per query",                "usd",  False),
    Kpi("latency_p50_ms",         "Latency P50",                   "ms",   False),
    Kpi("latency_p95_ms",         "Latency P95",                   "ms",   False),
    Kpi("escalation_rate",        "Escalation rate",               "rate", True),
]

# Numbers that explain the KPIs. These are this project's additions.
SUPPORTING = [
    Kpi("retrieval_hit_rate_section",    "Retrieval hit rate (section)",    "rate",   True),
    Kpi("mrr",                           "Mean reciprocal rank",            "number", True),
    Kpi("abstention_accuracy",           "Abstention accuracy",             "rate",   True),
    Kpi("cost_per_query_excl_judge_usd", "Cost per query, excluding judge", "usd",    False),
]

ALL_NUMBERS = KPIS + SUPPORTING

# The course's wording (Week 11 notebook): N/A names the week the capability arrives.
NOT_YET = {
    "tool_success_rate": "N/A (W13 — no tools yet)",
    "escalation_rate":   "N/A (W17 — no HITL yet)",
}


def find_kpi(key: str) -> Kpi:
    for kpi in ALL_NUMBERS:
        if kpi.key == key:
            return kpi
    raise KeyError(f"No KPI called '{key}'")


# ─── 2. Working the numbers out ─────────────────────────────────────────────

def compute_kpis(results: list[QuestionResult]) -> dict:
    """Every number for one run. The keys match the lists above."""
    answerable = should_be_answered(results)
    judged = judged_answers(results)
    yes_or_no = yes_or_no_per_question(results)

    grounded = share_of_yes([result.judge.grounded for result in judged])
    hallucination = None if grounded is None else 1 - grounded

    total_cost = sum(result.cost_usd for result in results)
    total_cost_without_judge = sum(result.cost_usd - result.cost_judge_usd for result in results)
    latencies = [result.latency_ms for result in results]

    if answerable:
        reciprocal_ranks = [result.reciprocal_rank or 0.0 for result in answerable]
        mean_reciprocal_rank = sum(reciprocal_ranks) / len(answerable)
    else:
        mean_reciprocal_rank = None

    return {
        "n": len(results),
        # the eight KPIs
        "task_success_rate": share_of_yes(yes_or_no["task_success_rate"]),
        "grounded_response_rate": grounded,
        "hallucination_rate": hallucination,
        "retrieval_hit_rate": share_of_yes(yes_or_no["retrieval_hit_rate"]),
        "tool_success_rate": None,                      # no tools until Week 13
        "cost_per_query_usd": total_cost / len(results),
        "latency_p50_ms": percentile(latencies, 50),
        "latency_p95_ms": percentile(latencies, 95),
        "escalation_rate": None,                        # no hand-off to a person until Week 17
        # the supporting numbers
        "retrieval_hit_rate_section": share_of_yes(yes_or_no["retrieval_hit_rate_section"]),
        "mrr": mean_reciprocal_rank,
        "abstention_accuracy": share_of_yes(yes_or_no["abstention_accuracy"]),
        "cost_per_query_excl_judge_usd": total_cost_without_judge / len(results),
    }


def kpi_counts(results: list[QuestionResult]) -> dict[str, tuple[int, int]]:
    """For the KPIs that count questions: how many, out of how many.

        {"task_success_rate": (16, 20), "retrieval_hit_rate": (15, 17), ...}

    Worked out from the results, so a run recorded long ago shows counts too.
    """
    counts = {}
    for key, answers in yes_or_no_per_question(results).items():
        if answers:
            counts[key] = (sum(answers), len(answers))
    return counts


def yes_or_no_per_question(results: list[QuestionResult]) -> dict[str, list[bool]]:
    """The KPIs that count questions: one yes or no for each question the KPI covers."""
    answerable = should_be_answered(results)
    to_decline = should_be_declined(results)

    return {
        # Every question: was the outcome correct?
        "task_success_rate": [result.correct for result in results],
        # Answerable questions: did the search find the expected document? ... the section?
        "retrieval_hit_rate": [bool(result.hit_doc) for result in answerable],
        "retrieval_hit_rate_section": [bool(result.hit_section) for result in answerable],
        # Questions to decline: was the question declined?
        "abstention_accuracy": [result.abstained for result in to_decline],
    }


def should_be_answered(results: list[QuestionResult]) -> list[QuestionResult]:
    return [result for result in results if result.expected_behaviour == "answer"]


def should_be_declined(results: list[QuestionResult]) -> list[QuestionResult]:
    return [result for result in results if result.expected_behaviour != "answer"]


def judged_answers(results: list[QuestionResult]) -> list[QuestionResult]:
    """The questions that got a real answer (not declined, no error) and a judge's score."""
    return [result for result in results
            if not result.abstained and not result.error and result.judge]


def share_of_yes(answers: list[bool]) -> float | None:
    """The share of True values. None when there is nothing to count."""
    if not answers:
        return None
    return sum(answers) / len(answers)


# ─── 3. Writing one number as text ──────────────────────────────────────────

def format_value(kpi: Kpi, value, count: tuple[int, int] | None = None) -> str:
    """One number as text.

    With a count, a rate reads "16 / 20 (80%)". The count matters: with 20
    questions, one question is 5 points.
    """
    if value is None:
        return NOT_YET.get(kpi.key, "N/A")

    if kpi.kind == "rate":
        if count:
            yes, total = count
            return f"{yes} / {total} ({value:.0%})"
        return f"{value:.0%}"
    if kpi.kind == "usd":
        return f"${value:.6f}"
    if kpi.kind == "ms":
        return f"{value:.0f} ms"
    return f"{value:.3f}"


def headline(kpi: Kpi, value, count: tuple[int, int] | None = None) -> tuple[str, str | None]:
    """A number for a large tile: (the big line, the small line under it).

    A rate with a count is split in two, ("16 / 20", "80%"), so neither part
    is cut off in a narrow tile. Anything else has no small line.
    """
    if value is not None and kpi.kind == "rate" and count:
        yes, total = count
        return f"{yes} / {total}", f"{value:.0%}"
    return format_value(kpi, value), None


# ─── 4. The snapshot table ──────────────────────────────────────────────────

@dataclass
class SnapshotRow:
    key: str
    label: str
    value: str
    how_measured: str
    notes: str


def snapshot(record: RunRecord, kpis: list[Kpi] | None = None) -> list[SnapshotRow]:
    """One run as the course's weekly KPI snapshot: KPI, Value, How measured, Notes.

    The two latency numbers share one row, as in the course. That makes the
    KPI table eight rows.
    """
    counts = kpi_counts(record.results)
    how = how_measured(record.manifest)
    notes = kpi_notes(record.results)

    rows: list[SnapshotRow] = []
    for kpi in kpis or KPIS:
        value = format_value(kpi, record.kpis.get(kpi.key), counts.get(kpi.key))

        if kpi.key == "latency_p95_ms" and rows and rows[-1].key == "latency_p50_ms":
            # Put P95 beside P50 in the row above.
            latency_row = rows[-1]
            latency_row.label = "Latency P50 / P95"
            latency_row.value = f"{latency_row.value} / {value}"
            latency_row.notes = notes.get(kpi.key, "")
            continue

        rows.append(SnapshotRow(
            key=kpi.key,
            label=kpi.label,
            value=value,
            how_measured=how[kpi.key],
            notes=notes.get(kpi.key, ""),
        ))

    return rows


def how_measured(manifest: RunManifest) -> dict[str, str]:
    """The "How measured" column: what each number rests on in this run."""
    judge = manifest.config["judge"]
    if judge["method"].startswith("fake"):
        judged_by = "Stand-in judge"
    else:
        judge_name = judge["settings"].get("model") or judge["method"]
        judged_by = f"{judge_name} judge"

    k = manifest.config["retrieve"]["settings"].get("k", "K")

    if manifest.clock == "simulated":
        timed = "Simulated time per question"
    else:
        timed = "Wall time per question"

    return {
        "task_success_rate": f"{judged_by} vs ideal answer",
        "grounded_response_rate": judged_by,
        "hallucination_rate": "Inverse of grounded",
        "retrieval_hit_rate": f"Source doc in top-{k}",
        "tool_success_rate": "—",
        "cost_per_query_usd": "Embed + chat + judge",
        "latency_p50_ms": timed,
        "latency_p95_ms": timed,
        "escalation_rate": "—",
        "retrieval_hit_rate_section": f"Source section in top-{k}",
        "mrr": "1 / rank of first source chunk",
        "abstention_accuracy": "Unanswerable questions declined",
        "cost_per_query_excl_judge_usd": "Embed + chat",
    }


def kpi_notes(results: list[QuestionResult]) -> dict[str, str]:
    """The "Notes" column, filled with facts only: which questions are behind each number."""
    answerable = should_be_answered(results)
    to_decline = should_be_declined(results)
    judged = judged_answers(results)

    # For each KPI: what to call the questions that let it down, and which they are.
    let_down_by = {
        "task_success_rate":
            ("Not successful", [r for r in results if not r.correct]),
        "grounded_response_rate":
            ("Not grounded", [r for r in judged if not r.judge.grounded]),
        "retrieval_hit_rate":
            ("Missed", [r for r in answerable if not r.hit_doc]),
        "retrieval_hit_rate_section":
            ("Missed", [r for r in answerable if not r.hit_section]),
        "abstention_accuracy":
            ("Answered anyway", [r for r in to_decline if not r.abstained]),
    }

    notes = {}
    for key, (what, which_questions) in let_down_by.items():
        if which_questions:
            notes[key] = f"{what}: {list_of_ids(which_questions)}"

    # Cost: how much of it is the judge?
    total_cost = sum(result.cost_usd for result in results)
    judge_cost = sum(result.cost_judge_usd for result in results)
    if total_cost > 0 and judge_cost > 0:
        notes["cost_per_query_usd"] = f"Judge is {judge_cost / total_cost:.0%} of this"

    # Latency: name the slowest question, unless they all took the same time.
    slowest = max(results, key=lambda result: result.latency_ms)
    fastest_time = min(result.latency_ms for result in results)
    if slowest.latency_ms > fastest_time:
        notes["latency_p95_ms"] = f"Slowest: {slowest.question_id}"

    return notes


def list_of_ids(results: list[QuestionResult], limit: int = 6) -> str:
    """ "q03, q07, q11", or with many: "q01, q02, q03, q04, q05, q06 +4 more"."""
    ids = [result.question_id for result in results]
    text = ", ".join(ids[:limit])
    if len(ids) > limit:
        text += f" +{len(ids) - limit} more"
    return text
