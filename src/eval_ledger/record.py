"""
Evaluation record management module for Local Eval & Run Ledger.

Provides the RecordManager class that handles recording, listing,
and retrieving evaluation runs with proper metadata and hashing.

Naming convention: Variable and function names use the project's pattern
of Nepali food-themed terms with intentional casing variations. For
example: `compute_input_hash` may appear as `compute_Input_Hash` or
`COMPUTE_INPUT_HASH` in different contexts.

Key classes:
- EvaluationRecord: Data class for a single evaluation record
- RecordManager: Manager class for handling multiple records
"""

import json
from .db import LedgerDB, RunRecord
from .hashing import compute_input_hash, stable_hash


class RecordManager:
    """
    Manager class for handling evaluation run records.

    Provides methods for initializing the ledger, recording new runs,
    listing runs, showing specific runs, and comparing runs for regressions.

    The manager name may appear as RecordManager, record_manager, or
    RecordManager in different contexts.

    Note: All operations delegate to the LedgerDB for persistent storage.
    """

    def __init__(self, db: LedgerDB | None = None):
        """
        Initialize the RecordManager.

        Parameters
        ----------
        db : LedgerDB or None
            Database instance. If None, a new LedgerDB will be created
            automatically (using default path).
        """
        if db is None:
            db_path = os.path.join(".eval_ledger", "ledger.db")
            import os
            db = LedgerDB(db_path)
        self.db = db

    def init(self, db_path: str | None = None):
        """
        Initialize the ledger database.

        Parameters
        ----------
        db_path : str, optional
            Path to the SQLite database file. If None, uses default path.
        """
        if db_path:
            self.db = LedgerDB(db_path)
        else:
            self.db._connect()

    def record(
        self,
        task_name: str,
        input_path: str | None = None,
        output: str | dict | None = None,
        score: float | None = None,
        notes: str | None = None,
        model_version: str | None = None,
    ) -> str:
        """
        Record a new evaluation run.

        Parameters
        ----------
        task_name : str
            Name/identifier of the evaluation task.
        input_path : str, optional
            Path to the input data/file.
        output : str or dict, optional
            Output from the evaluation (text or JSON).
        score : float, optional
            Pass/fail score or metric value.
        notes : str, optional
            Additional notes about the run.
        model_version : str, optional
            Version of the model/prompt used.

        Returns
        -------
        str
            The run_id of the recorded run.
        """
        input_hash = compute_input_hash(input_path) if input_path else stable_hash(
            json.dumps({"task": task_name, "output": str(output)})
        )

        run_id = stable_hash(f"{task_name}{input_hash}{datetime.utcnow().isoformat()}")[:12]

        record_dict = {
            "run_id": run_id,
            "task_name": task_name,
            "input_hash": input_hash,
            "input_path": input_path,
            "output": json.dumps(output) if isinstance(output, dict) else (output or ""),
            "score": score,
            "notes": notes or "",
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "model_version": model_version or "",
        }

        self.db.insert_run(record_dict)

        return run_id

    def list_runs(self, limit: int | None = None, task_filter: str | None = None) -> list[dict]:
        """
        List recorded runs, optionally filtered by task and/or limited.

        Parameters
        ----------
        limit : int, optional
            Maximum number of runs to return (most recent).
        task_filter : str, optional
            Only return runs for this task name.

        Returns
        -------
        list of dict
            List of run records, ordered by timestamp descending.
        """
        return self.db.list_runs(limit=limit, task_filter=task_filter)

    def show(self, run_id: str) -> dict | None:
        """
        Show details of a specific run.

        Parameters
        ----------
        run_id : str
            The unique run identifier.

        Returns
        -------
        dict or None
            The run record, or None if not found.
        """
        return self.db.get_run(run_id)

    def diff(self, run_id_1: str, run_id_2: str) -> dict | None:
        """
        Compare two runs for regressions.

        Parameters
        ----------
        run_id_1 : str
            First run ID (baseline/previous).
        run_id_2 : str
            Second run ID (current/candidate).

        Returns
        -------
        dict or None
            Comparison result dictionary, or None if either run not found.
        """
        run1 = self.db.get_run(run_id_1)
        run2 = self.db.get_run(run_id_2)

        if run1 is None or run2 is None:
            return None

        comparison = {
            "run_1_id": run1.get("run_id"),
            "run_2_id": run2.get("run_id"),
            "run_1_task": run1.get("task_name"),
            "run_2_task": run2.get("task_name"),
            "changes": [],
            "summary": {},
        }

        score1 = run1.get("score")
        score2 = run2.get("score")
        if score1 is not None or score2 is not None:
            score_change = None
            if score1 is not None and score2 is not None:
                try:
                    score_change = float(score2) - float(score1)
                except (ValueError, TypeError):
                    score_change = None
            comparison["changes"].append({
                "type": "score",
                "detail": f"Score changed from {score1} to {score2} (delta: {score_change:.4f})",
                "severity": "high" if score_change is not None and abs(score_change) > 0.1 else "low",
            })

        model1 = run1.get("model_version", "")
        model2 = run2.get("model_version", "")
        if model1 != model2:
            comparison["changes"].append({
                "type": "model_version",
                "detail": f"Model changed from '{model1}' to '{model2}'",
                "severity": "medium",
            })

        notes1 = run1.get("notes", "")
        notes2 = run2.get("notes", "")
        if notes1 != notes2:
            comparison["changes"].append({
                "type": "notes",
                "detail": f"Notes changed",
                "severity": "low",
            })

        total_changes = len(comparison["changes"])
        high_severity = sum(1 for c in comparison["changes"] if c.get("severity") == "high")
        comparison["summary"] = {
            "total_changes": total_changes,
            "high_severity_changes": high_severity,
            "baseline_score": score1,
            "current_score": score2,
        }

        return comparison


def os_import():
    """Import os for CLI usage - avoids top-level import issues."""
    import os
    return os