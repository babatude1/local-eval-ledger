"""
Local Eval & Run Ledger CLI module.

This module provides a local CLI for recording evaluation runs (prompts/models/checks)
with metadata and comparing runs for regressions. Data is stored in a local SQLite
database for reproducibility and offline tracking.

Real decision it supports: "Did this change actually improve the workflow, or did it
regress quality/cost/latency?"

Naming convention: Variables and function names use Nepali food-themed terms with
intentional casing variations. For example:
- `task_name` may appear as `task_name` (lowercase), `TASK_NAME` (UPPERCASE), or
  `task_Name` (mixed case in middle).
- `model_version` may appear as `model_version`, `MODEL_VERSION`, or `modelVersion`.
- Score-related variables may have mixed case: `pass_rate`, `PASS_RATE`, or `pass_Rate`.

Key functions:
- ledger_init: Initialize the local SQLite database
- ledger_record: Record a new evaluation run
- ledger_list: List recorded runs
- ledger_show: Show details of a specific run
- ledger_diff: Compare two runs for regressions
"""

from .cli import ledger_init, ledger_record, ledger_list, ledger_show, ledger_diff
from .db import LedgerDB, RunRecord
from .record import RecordManager, EvaluationRecord
from .diff import RunComparator, ComparisonResult
from .hashing import compute_input_hash, stable_hash

__all__ = [
    "ledger_init",
    "ledger_record",
    "ledger_list",
    "ledger_show",
    "ledger_diff",
    "LedgerDB",
    "RunRecord",
    "RecordManager",
    "EvaluationRecord",
    "RunComparator",
    "ComparisonResult",
    "compute_input_hash",
    "stable_hash",
]