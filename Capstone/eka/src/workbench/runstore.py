"""runstore.py — where runs and decisions are kept (one SQLite file, results.db).

A run is evidence. Once saved it cannot be changed or removed: the database
itself refuses every UPDATE and DELETE (see the triggers in open_database).

Four tables:

    runs               one row per run: its manifest and its KPIs
    question_results   one row per question of a run
    model_calls        one row per model call of a run
    decisions          one row per recorded decision: which run was chosen, and why

    store = RunStore("results.db")
    store.save_run(record)
    store.load_run(run_id)
    store.close()
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel

from src.pipeline.calls import ModelCall
from src.workbench.records import QuestionResult, RunManifest, RunRecord

TABLES = ("runs", "question_results", "model_calls", "decisions")

CREATE_TABLES = """
CREATE TABLE IF NOT EXISTS runs (
    run_id        TEXT PRIMARY KEY,
    label         TEXT NOT NULL,
    created_at    TEXT NOT NULL,
    mode          TEXT NOT NULL,
    config_hash   TEXT NOT NULL,
    manifest_json TEXT NOT NULL,
    kpis_json     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS question_results (
    run_id        TEXT NOT NULL REFERENCES runs(run_id),
    question_id   TEXT NOT NULL,
    correct       INTEGER NOT NULL,
    result_json   TEXT NOT NULL,
    PRIMARY KEY (run_id, question_id)
);
CREATE TABLE IF NOT EXISTS model_calls (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        TEXT NOT NULL REFERENCES runs(run_id),
    question_id   TEXT,
    stage         TEXT NOT NULL,
    model         TEXT NOT NULL,
    tokens_in     INTEGER NOT NULL,
    tokens_out    INTEGER NOT NULL,
    cost_usd      REAL NOT NULL,
    latency_ms    REAL NOT NULL,
    retries       INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
    decision_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at         TEXT NOT NULL,
    stage              TEXT NOT NULL,
    question           TEXT NOT NULL,
    chosen_run         TEXT NOT NULL REFERENCES runs(run_id),
    rejected_runs_json TEXT NOT NULL,
    reason             TEXT NOT NULL,
    revisit_when       TEXT NOT NULL
);
"""


class Decision(BaseModel):
    decision_id: int
    created_at: str
    stage: str                  # the stage the decision is about, e.g. "chunk"
    question: str               # what was being decided
    chosen_run: str
    rejected_runs: list[str]
    reason: str
    revisit_when: str           # the condition under which to look again


class RunStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.database = open_database(self.path)

    def close(self) -> None:
        self.database.close()

    # These two let a store be used as "with RunStore(path) as store:",
    # which closes it at the end of the block even if something goes wrong.
    def __enter__(self) -> "RunStore":
        return self

    def __exit__(self, *error_details) -> None:
        self.close()

    # ─── Runs ───────────────────────────────────────────────────────────────

    def save_run(self, record: RunRecord) -> None:
        """Save a run with its question results and model calls: all of it, or none of it."""
        manifest = record.manifest

        result_rows = []
        for result in record.results:
            result_rows.append((manifest.run_id, result.question_id, int(result.correct),
                                result.model_dump_json()))

        call_rows = []
        for call in record.calls:
            call_rows.append((manifest.run_id, call.question_id, call.stage, call.model,
                              call.tokens_in, call.tokens_out, call.cost_usd, call.latency_ms,
                              call.retries))

        with self.database:     # one transaction
            self.database.execute(
                "INSERT INTO runs VALUES (?, ?, ?, ?, ?, ?, ?)",
                (manifest.run_id, manifest.label, manifest.created_at, manifest.mode,
                 manifest.config_hash, manifest.model_dump_json(), json.dumps(record.kpis)))
            self.database.executemany(
                "INSERT INTO question_results VALUES (?, ?, ?, ?)",
                result_rows)
            self.database.executemany(
                "INSERT INTO model_calls (run_id, question_id, stage, model, tokens_in, "
                "tokens_out, cost_usd, latency_ms, retries) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                call_rows)

    def list_runs(self) -> list[dict]:
        """Every run, newest first, as {"manifest": ..., "kpis": ...}."""
        rows = self.database.execute(
            "SELECT manifest_json, kpis_json FROM runs "
            "ORDER BY created_at DESC, rowid DESC").fetchall()

        runs = []
        for manifest_json, kpis_json in rows:
            runs.append({"manifest": read_manifest(manifest_json), "kpis": json.loads(kpis_json)})
        return runs

    def load_run(self, run_id: str) -> RunRecord:
        """One run, complete. An unknown id is a KeyError."""
        run_row = self.database.execute(
            "SELECT manifest_json, kpis_json FROM runs WHERE run_id = ?",
            (run_id,)).fetchone()
        if run_row is None:
            raise KeyError(f"No run with id '{run_id}'")
        manifest_json, kpis_json = run_row

        result_rows = self.database.execute(
            "SELECT result_json FROM question_results WHERE run_id = ? ORDER BY question_id",
            (run_id,)).fetchall()
        results = [QuestionResult.model_validate_json(result_json)
                   for (result_json,) in result_rows]

        call_rows = self.database.execute(
            "SELECT question_id, stage, model, tokens_in, tokens_out, cost_usd, latency_ms, "
            "retries FROM model_calls WHERE run_id = ? ORDER BY id",
            (run_id,)).fetchall()
        calls = []
        for row in call_rows:
            question_id, stage, model, tokens_in, tokens_out, cost, latency_ms, retries = row
            calls.append(ModelCall(question_id=question_id, stage=stage, model=model,
                                   tokens_in=tokens_in, tokens_out=tokens_out, cost_usd=cost,
                                   latency_ms=latency_ms, retries=retries))

        return RunRecord(
            manifest=read_manifest(manifest_json),
            kpis=json.loads(kpis_json),
            results=results,
            calls=calls,
        )

    # ─── Decisions ──────────────────────────────────────────────────────────

    def add_decision(self, stage: str, question: str, chosen_run: str,
                     rejected_runs: list[str], reason: str, revisit_when: str) -> int:
        """Record which run was chosen and why. Returns the decision's number."""
        if not reason.strip():
            raise ValueError("A decision needs a reason.")

        # Every run that a decision names must exist.
        for run_id in [chosen_run, *rejected_runs]:
            self.load_run(run_id)

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self.database:
            inserted = self.database.execute(
                "INSERT INTO decisions (created_at, stage, question, chosen_run, "
                "rejected_runs_json, reason, revisit_when) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (now, stage, question, chosen_run, json.dumps(rejected_runs),
                 reason.strip(), revisit_when.strip()))
        return inserted.lastrowid

    def list_decisions(self) -> list[Decision]:
        """Every decision, newest first."""
        rows = self.database.execute(
            "SELECT decision_id, created_at, stage, question, chosen_run, rejected_runs_json, "
            "reason, revisit_when FROM decisions ORDER BY decision_id DESC").fetchall()

        decisions = []
        for (decision_id, created_at, stage, question, chosen_run, rejected_runs_json,
             reason, revisit_when) in rows:
            decisions.append(Decision(
                decision_id=decision_id,
                created_at=created_at,
                stage=stage,
                question=question,
                chosen_run=chosen_run,
                rejected_runs=json.loads(rejected_runs_json),
                reason=reason,
                revisit_when=revisit_when,
            ))
        return decisions

    def load_decision(self, decision_id: int) -> Decision:
        for decision in self.list_decisions():
            if decision.decision_id == decision_id:
                return decision
        raise KeyError(f"No decision {decision_id}")


# ─── Opening the file ───────────────────────────────────────────────────────

def open_database(path: Path) -> sqlite3.Connection:
    """Open results.db, creating the tables and the "no changes" triggers if they are missing."""
    database = sqlite3.connect(path)
    database.execute("PRAGMA foreign_keys = ON")
    database.executescript(CREATE_TABLES)

    # A trigger is a rule the database runs by itself. These two, on every
    # table, stop any UPDATE or DELETE with the message "<table> is append-only".
    for table in TABLES:
        for action in ("UPDATE", "DELETE"):
            database.execute(
                f"CREATE TRIGGER IF NOT EXISTS {table}_no_{action.lower()} "
                f"BEFORE {action} ON {table} "
                f"BEGIN SELECT RAISE(ABORT, '{table} is append-only'); END")

    database.commit()
    return database


def read_manifest(manifest_json: str) -> RunManifest:
    """A stored manifest as a RunManifest.

    Runs recorded before 2026-12-26 call a method's settings "params". They
    cannot be rewritten (the store is append-only), so the name is put right
    here, as they are read.
    """
    manifest = json.loads(manifest_json)
    for choice in manifest["config"].values():
        if "params" in choice:
            choice["settings"] = choice.pop("params")
    return RunManifest(**manifest)
