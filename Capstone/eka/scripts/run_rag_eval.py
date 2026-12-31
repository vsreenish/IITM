"""run_rag_eval.py — make one run from the command line and record it.

Run with (from the eka folder):

    python scripts/run_rag_eval.py --fake --label baseline
    python scripts/run_rag_eval.py --fake --label try-fixed --project fixture --set chunk=fixed --set chunk.size=200
    python scripts/run_rag_eval.py --label first-real --project fixture

--fake uses the offline stand-ins: no API key, no cost. Its numbers prove the
pipeline is wired up; they say nothing about answer quality.

Without --fake the real models are used (see live_config in src/workbench/config.py).
That needs OPENAI_API_KEY in the .env file, and it costs money.

--set changes one thing in the configuration:

    --set chunk=fixed          use another method for a stage
    --set chunk.size=200       change one setting of the stage's method

The run is saved in results.db, so it also appears on the workbench's screens.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Let Python find the "src" folder when this file is run as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.eval.golden import check_golden, load_golden  # noqa: E402
from src.eval.kpi import ALL_NUMBERS, format_value, kpi_counts  # noqa: E402
from src.ingest.loaders import load_corpus  # noqa: E402
from src.workbench.config import PipelineConfig, StageChoice, live_config, offline_config  # noqa: E402
from src.workbench.projects import projects, results_db  # noqa: E402
from src.workbench.runner import run_pipeline  # noqa: E402
from src.workbench.runstore import RunStore  # noqa: E402


def main(arguments: list[str] | None = None) -> int:
    make_the_console_accept_any_character()
    options = read_options(arguments)

    # Step 1: find the documents and the golden set.
    project = projects()[options.project]
    corpus_folder = Path(options.corpus) if options.corpus else project.corpus_dir
    golden_path = Path(options.golden) if options.golden else project.golden_path

    if not golden_path.exists() or not load_golden(golden_path):
        print(f"No golden set at {golden_path}.\n"
              f"The {project.name} golden set has not been written yet. "
              "Write it on the Golden set screen, or try the pipeline now with: --project fixture")
        return 2

    # Step 2: build the configuration.
    starting_point = offline_config() if options.fake else live_config()
    config = apply_changes(starting_point, options.changes)

    # Step 3: make the run.
    store = None if options.no_save else RunStore(results_db())
    record = run_pipeline(config, corpus_folder, golden_path, options.label,
                          store=store, project=options.project)

    # Step 4: print the result.
    print_the_run(record)

    checks_to_fix = [issue for issue in check_golden(load_golden(golden_path),
                                                     load_corpus(corpus_folder))
                     if issue.level == "fix"]
    if checks_to_fix and options.project != "fixture":
        print(f"Golden set: {len(checks_to_fix)} check(s) still to fix "
              "(see the Golden set screen).")

    if store is None:
        print("Not recorded (--no-save).")
    else:
        print(f"Recorded in {results_db()}")
    return 0


# ─── Reading the command line ───────────────────────────────────────────────

def read_options(arguments: list[str] | None):
    parser = argparse.ArgumentParser(
        description="Run the golden set through one configuration and record it.")
    parser.add_argument("--fake", action="store_true",
                        help="use the offline stand-ins (no API key, no cost)")
    parser.add_argument("--label", required=True,
                        help="name for this run, e.g. baseline")
    parser.add_argument("--project", default="northwind", choices=sorted(projects()))
    parser.add_argument("--corpus", help="corpus folder (instead of the project's)")
    parser.add_argument("--golden", help="golden set file (instead of the project's)")
    parser.add_argument("--set", action="append", default=[], dest="changes",
                        metavar="STAGE[.SETTING]=VALUE")
    parser.add_argument("--no-save", action="store_true", help="do not record the run")
    return parser.parse_args(arguments)


def apply_changes(config: PipelineConfig, changes: list[str]) -> PipelineConfig:
    """Apply each --set to the configuration.

        "chunk=fixed"       →  the chunk stage uses the "fixed" method
        "chunk.size=200"    →  the chunk stage's method gets size 200
    """
    stages = {stage: choice.model_copy(deep=True) for stage, choice in config.stages.items()}

    for change in changes:
        target, _, value = change.partition("=")            # "chunk.size", "200"
        stage, _, setting = target.partition(".")           # "chunk", "size"

        if stage not in stages or not value:
            raise SystemExit(f"Cannot read --set {change!r}. "
                             "Use stage=method or stage.setting=value.")

        if setting:
            stages[stage].settings[setting] = json.loads(value)     # "200" → 200, "true" → True
        else:
            stages[stage] = StageChoice(method=value)

    return PipelineConfig(stages=stages)


# ─── Printing ───────────────────────────────────────────────────────────────

def print_the_run(record) -> None:
    manifest = record.manifest

    print(f"\nRun {manifest.run_id}  label={manifest.label}  mode={manifest.mode.upper()}  "
          f"config={manifest.config_hash}")
    print(f"{manifest.n_docs} documents, {manifest.index_stats['n_chunks']} chunks, "
          f"{manifest.n_questions} questions")
    print(f"Embeddings: {manifest.index_stats['embeddings_reused']} reused, "
          f"{manifest.index_stats['embeddings_built']} built\n")

    if manifest.mode == "fake":
        print("OFFLINE STAND-INS: these numbers prove the wiring, not answer quality.\n")

    counts = kpi_counts(record.results)
    for kpi in ALL_NUMBERS:
        value = format_value(kpi, record.kpis[kpi.key], counts.get(kpi.key))
        print(f"  {kpi.label:<36} {value}")

    not_successful = [result.question_id for result in record.results if not result.correct]
    print(f"\nNot successful: {', '.join(not_successful) if not_successful else 'none'}")


def make_the_console_accept_any_character() -> None:
    """A Windows console cannot print "—" or "→" unless it is switched to UTF-8."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    sys.exit(main())
