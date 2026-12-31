"""compare.py — put two runs side by side.

    comparison = compare(run_a, run_b)

A is the baseline and B is the candidate. Every change is "B minus A". The
comparison answers four questions:

    1. What was changed between the two runs?           setting_changes
    2. Is it a fair comparison?                         warnings
    3. How did each number move?                        kpis
    4. Which questions were fixed, and which broke?     questions, fixed, broke
"""
from __future__ import annotations

from pydantic import BaseModel

from src.eval.kpi import KPIS, SUPPORTING, Kpi, format_value, kpi_counts
from src.workbench.menu import STAGES
from src.workbench.records import RunManifest, RunRecord

SAME = 1e-12        # two numbers closer than this are treated as equal


class KpiRow(BaseModel):
    """One number, in both runs."""
    key: str
    label: str
    kind: str
    higher_is_better: bool
    a: float | None
    b: float | None
    a_text: str
    b_text: str
    a_count: tuple[int, int] | None = None      # for a KPI that counts questions: (how many, out of)
    b_count: tuple[int, int] | None = None
    delta_text: str
    better: str         # "a", "b", "same" or "n/a"
    supporting: bool


class QuestionRow(BaseModel):
    """One question, in both runs."""
    question_id: str
    question: str
    a_correct: bool
    b_correct: bool
    change: str         # "FIXED", "BROKE" or "same"


class Comparison(BaseModel):
    a: RunManifest
    b: RunManifest
    differing_stages: list[str]
    setting_changes: list[str]
    kpis: list[KpiRow]
    questions: list[QuestionRow]
    fixed: int
    broke: int
    warnings: list[str]


def compare(a: RunRecord, b: RunRecord) -> Comparison:
    """Compare baseline A with candidate B."""
    if a.manifest.mode != b.manifest.mode:
        raise ValueError(
            f"Run {a.manifest.run_id} is {a.manifest.mode} and run {b.manifest.run_id} is "
            f"{b.manifest.mode}. Offline stand-in runs prove wiring only and are never "
            "compared with live runs.")

    # 1. What was changed?
    differing_stages = [stage for stage in STAGES
                        if a.manifest.config[stage] != b.manifest.config[stage]]
    setting_changes = describe_setting_changes(a.manifest.config, b.manifest.config)

    # 3. How did each number move?
    kpi_rows = compare_kpis(a, b)

    # 4. Which questions changed?
    question_rows = compare_questions(a, b)
    fixed = sum(row.change == "FIXED" for row in question_rows)
    broke = sum(row.change == "BROKE" for row in question_rows)

    # 2. Is it a fair comparison?
    warnings = fairness_warnings(a.manifest, b.manifest, differing_stages)
    net_change = abs(fixed - broke)
    if question_rows and net_change == 1 and a.manifest.mode == "live":
        one_question_in_points = 100 / len(question_rows)
        warnings.append(
            f"The net change is one question out of {len(question_rows)} "
            f"({one_question_in_points:.0f} points). Treat it as noise unless a repeat run agrees.")

    return Comparison(
        a=a.manifest,
        b=b.manifest,
        differing_stages=differing_stages,
        setting_changes=setting_changes,
        kpis=kpi_rows,
        questions=question_rows,
        fixed=fixed,
        broke=broke,
        warnings=warnings,
    )


# ─── 1. What was changed? ───────────────────────────────────────────────────

def describe_setting_changes(config_a: dict, config_b: dict) -> list[str]:
    """What differs between two configurations, in plain words.

        ["chunk: method fixed → sentence", "retrieve.dense: k 3 → 5"]
    """
    changes = []

    for stage in STAGES:
        choice_a = config_a[stage]
        choice_b = config_b[stage]

        if choice_a["method"] != choice_b["method"]:
            changes.append(f"{stage}: method {choice_a['method']} → {choice_b['method']}")
            continue

        settings_a = choice_a["settings"]
        settings_b = choice_b["settings"]
        for name in sorted(set(settings_a) | set(settings_b)):
            value_a = settings_a.get(name)
            value_b = settings_b.get(name)
            if value_a != value_b:
                changes.append(f"{stage}.{choice_a['method']}: {name} {value_a} → {value_b}")

    return changes


# ─── 2. Is it a fair comparison? ────────────────────────────────────────────

def fairness_warnings(a: RunManifest, b: RunManifest, differing_stages: list[str]) -> list[str]:
    """Everything that makes the two runs hard to compare."""
    warnings = []

    if a.mode == "fake":
        warnings.append(
            "Both runs used offline stand-ins. The numbers prove the wiring works; "
            "they say nothing about real answer quality.")

    if a.golden_hash != b.golden_hash:
        warnings.append(
            "The golden sets differ. The two runs were measured against different questions "
            "or answer keys, so their quality numbers are not comparable.")

    if a.corpus_hash != b.corpus_hash:
        warnings.append(
            "The document sets differ. A change in the numbers may come from the documents, "
            "not from the configuration.")

    if "judge" in differing_stages:
        warnings.append(
            "The judge differs. Correctness and grounding were scored by different rulers; "
            "compare retrieval, cost and latency only.")

    if a.price_table_version != b.price_table_version:
        warnings.append("The price tables differ, so cost figures are not comparable.")

    stages_changed = [stage for stage in differing_stages if stage != "judge"]
    if len(stages_changed) > 1:
        warnings.append(
            f"More than one stage changed ({', '.join(stages_changed)}). You cannot tell which "
            "change caused the difference. Change one thing at a time.")

    if not differing_stages:
        warnings.append(
            "The two runs used the same configuration. Any difference is run-to-run variation.")

    return warnings


# ─── 3. How did each number move? ───────────────────────────────────────────

def compare_kpis(a: RunRecord, b: RunRecord) -> list[KpiRow]:
    counts_a = kpi_counts(a.results)
    counts_b = kpi_counts(b.results)

    rows = []
    for kpi in KPIS + SUPPORTING:
        value_a = a.kpis.get(kpi.key)
        value_b = b.kpis.get(kpi.key)

        if value_a is None or value_b is None:
            delta_text = "—"
            better = "n/a"
        else:
            delta_text = describe_change(kpi, value_a, value_b)
            better = which_is_better(kpi, value_a, value_b)

        rows.append(KpiRow(
            key=kpi.key,
            label=kpi.label,
            kind=kpi.kind,
            higher_is_better=kpi.higher_is_better,
            a=value_a,
            b=value_b,
            a_text=format_value(kpi, value_a, counts_a.get(kpi.key)),
            b_text=format_value(kpi, value_b, counts_b.get(kpi.key)),
            a_count=counts_a.get(kpi.key),
            b_count=counts_b.get(kpi.key),
            delta_text=delta_text,
            better=better,
            supporting=kpi in SUPPORTING,
        ))
    return rows


def describe_change(kpi: Kpi, value_a: float, value_b: float) -> str:
    """B minus A as text: "+10 pts", "-0.000120", "+35 ms"."""
    change = value_b - value_a
    if abs(change) < SAME:
        return "0"

    if kpi.kind == "rate":
        return f"{change * 100:+.0f} pts"       # a change in a percentage is given in points
    if kpi.kind == "usd":
        return f"{change:+.6f}"
    if kpi.kind == "ms":
        return f"{change:+.0f} ms"
    return f"{change:+.3f}"


def which_is_better(kpi: Kpi, value_a: float, value_b: float) -> str:
    if abs(value_b - value_a) < SAME:
        return "same"

    b_is_higher = value_b > value_a
    if b_is_higher == kpi.higher_is_better:
        return "b"
    return "a"


# ─── 4. Which questions changed? ────────────────────────────────────────────

def compare_questions(a: RunRecord, b: RunRecord) -> list[QuestionRow]:
    """One row per question that is in both runs."""
    results_b = {result.question_id: result for result in b.results}

    rows = []
    for result_a in a.results:
        result_b = results_b.get(result_a.question_id)
        if result_b is None:
            continue

        if result_a.correct == result_b.correct:
            change = "same"
        elif result_b.correct:
            change = "FIXED"
        else:
            change = "BROKE"

        rows.append(QuestionRow(
            question_id=result_a.question_id,
            question=result_a.question,
            a_correct=result_a.correct,
            b_correct=result_b.correct,
            change=change,
        ))
    return rows
