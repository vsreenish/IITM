"""export.py — turn a recorded decision into an evidence table an ADR can cite.

The export is a Markdown file under docs/evidence/. It holds numbers and run
ids only. The reasoning in the ADR itself is written by a person.

The file has these parts, in this order:

    the decision          what was chosen, what was rejected, the reason given
    ## Runs               the runs it rests on, with their fingerprints
    ## What differs       how each rejected run differs from the chosen one
    ## KPIs               every number, one column per run
    ## Per question       correct or not, one column per run
    ## Cautions           anything that makes the comparison less than fair
"""
from __future__ import annotations

import re
from pathlib import Path

from src.eval.kpi import KPIS, SUPPORTING, format_value, kpi_counts
from src.workbench.compare import compare
from src.workbench.records import RunRecord
from src.workbench.runstore import Decision, RunStore

FAKE_BANNER = ("> **OFFLINE STAND-IN RUNS.** These numbers prove that the pipeline is wired up "
               "correctly. They are not evidence of answer quality and must not be cited "
               "in an ADR.")


def export_evidence(store: RunStore, decision_id: int, out_folder: str | Path) -> Path:
    """Write the evidence file for a decision. Returns where it was written."""
    decision = store.load_decision(decision_id)

    # The file name comes from the decision's number and its question:
    # decision-003-which-chunk-size-for-the-baseline.md
    words = re.sub(r"[^a-z0-9]+", "-", decision.question.lower()).strip("-")[:50]
    file_name = f"decision-{decision.decision_id:03d}-{words or 'decision'}.md"

    path = Path(out_folder) / file_name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(evidence_markdown(store, decision_id), encoding="utf-8")
    return path


def evidence_markdown(store: RunStore, decision_id: int) -> str:
    """The whole evidence file as text."""
    decision = store.load_decision(decision_id)
    chosen = store.load_run(decision.chosen_run)
    rejected = [store.load_run(run_id) for run_id in decision.rejected_runs]

    runs = [chosen, *rejected]                  # the chosen run always comes first
    run_names = [f"{run.manifest.label} (`{run.manifest.run_id}`)" for run in runs]

    what_differs, cautions = what_differs_lines(chosen, rejected)

    lines = []
    lines += decision_lines(decision, runs, run_names)
    lines += ["", "## Runs", "", runs_table(runs)]
    lines += ["", "## What differs from the chosen run", ""] + what_differs
    lines += ["", "## KPIs", "", kpi_table(runs, run_names)]
    lines += ["", "## Per question (correct?)", "", per_question_table(chosen, runs, run_names)]
    if cautions:
        lines += ["", "## Cautions", ""] + [f"- {caution}" for caution in cautions]

    return "\n".join(lines) + "\n"


# ─── The parts of the file ──────────────────────────────────────────────────

def decision_lines(decision: Decision, runs: list[RunRecord], run_names: list[str]) -> list[str]:
    lines = [f"# Evidence for decision {decision.decision_id}: {decision.question}", ""]

    any_run_is_fake = any(run.manifest.mode == "fake" for run in runs)
    if any_run_is_fake:
        lines += [FAKE_BANNER, ""]

    chosen_name = run_names[0]
    rejected_names = ", ".join(run_names[1:]) or "none"

    lines += [
        f"- Stage: {decision.stage}",
        f"- Recorded: {decision.created_at}",
        f"- Chosen: {chosen_name}",
        f"- Rejected: {rejected_names}",
        f"- Reason: {decision.reason}",
        f"- Revisit when: {decision.revisit_when or 'not stated'}",
    ]
    return lines


def runs_table(runs: list[RunRecord]) -> str:
    header = ["Run", "Label", "Mode", "Created (UTC)", "Config", "Corpus", "Golden set",
              "Questions", "Code"]

    rows = []
    for run in runs:
        manifest = run.manifest

        code = manifest.code_version.get("commit", "?")
        if manifest.code_version.get("dirty"):
            code += "+changes"

        rows.append([
            f"`{manifest.run_id}`",
            manifest.label,
            manifest.mode,
            manifest.created_at,
            f"`{manifest.config_hash}`",
            f"`{manifest.corpus_hash}`",
            f"`{manifest.golden_hash}`",
            manifest.n_questions,
            code,
        ])
    return markdown_table(header, rows)


def what_differs_lines(chosen: RunRecord, rejected: list[RunRecord]) -> tuple[list[str], list[str]]:
    """Return (one line per rejected run, the cautions raised by the comparisons)."""
    if not rejected:
        return ["- No alternative was recorded."], []

    lines = []
    cautions = []

    for other in rejected:
        comparison = compare(other, chosen)     # from the rejected run to the chosen one
        changes = "; ".join(comparison.setting_changes) or "nothing (same configuration)"

        lines.append(
            f"- `{other.manifest.run_id}` → `{chosen.manifest.run_id}`: {changes}. "
            f"Questions fixed: {comparison.fixed}, broken: {comparison.broke}.")

        for warning in comparison.warnings:
            if warning not in cautions:
                cautions.append(warning)

    return lines, cautions


def kpi_table(runs: list[RunRecord], run_names: list[str]) -> str:
    counts_per_run = [kpi_counts(run.results) for run in runs]

    rows = []
    for kpi in KPIS + SUPPORTING:
        row = [kpi.label]
        for run, counts in zip(runs, counts_per_run):
            row.append(format_value(kpi, run.kpis.get(kpi.key), counts.get(kpi.key)))
        rows.append(row)

    return markdown_table(["KPI", *run_names], rows)


def per_question_table(chosen: RunRecord, runs: list[RunRecord], run_names: list[str]) -> str:
    results_per_run = []
    for run in runs:
        results_per_run.append({result.question_id: result for result in run.results})

    rows = []
    for question in chosen.results:
        row = [f"{question.question_id}: {question.question}"]
        for results in results_per_run:
            result = results.get(question.question_id)
            if result is None:
                row.append("—")                 # this run did not have the question
            else:
                row.append("yes" if result.correct else "no")
        rows.append(row)

    return markdown_table(["Question", *run_names], rows)


def markdown_table(header: list[str], rows: list[list]) -> str:
    """A Markdown table. A "|" inside a cell is escaped so it does not split the cell."""
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join("---" for _ in header) + "|",
    ]
    for row in rows:
        cells = [str(cell).replace("|", "\\|") for cell in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)
