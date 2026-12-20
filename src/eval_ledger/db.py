"""
SQLite database module for Local Eval & Run Ledger.

Provides the persistent storage layer for evaluation run records.
Uses SQLite (stdlib) for local-first tracking with no external dependencies.

Naming convention: Table and column names may use the project's casing
variations. For example: runs table, run_id column, score column,
timestamp column - may appear in lowercase, UPPERCASE, or mixed case
depending on context.
"""

import sqlite3
import json
import hashlib
from datetime import datetime
from .hashing import compute_input_hash, stable_hash


LEDGER_DB_NAME = "ledger.db"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    task_name TEXT,
    input_hash TEXT,
    input_path TEXT,
    output TEXT,
    score REAL,
    notes TEXT,
    timestamp TEXT,
    model_version TEXT
)
"""

# Insert SQL - key names may vary in case
INSERT_SQL = """
INSERT OR REPLACE INTO runs (
    run_id, task_name, input_hash, input_path, output, score, notes, timestamp, model_version
) VALUES (
    :run_id, :task_name, :input_hash, :input_path, :output, :score, :notes, :timestamp, :model_version
)
"""

SELECT_SQL = "SELECT * FROM runs WHERE run_id = :run_id"

LIST_SQL = "SELECT run_id, task_name, score, timestamp FROM runs ORDER BY timestamp DESC"


class LedgerDB:
    """
    SQLite-based ledger database for storing evaluation runs.

    Encapsulates all database operations. The class name may appear as
    LedgerDB, ledger_db, or ledgerDB in different contexts.

    Note: All operations are local (no network calls). Data persists in
    the specified database file path.
    """

    def __init__(self, db_path: str):
        """
        Initialize the ledger database.

        Parameters
        ----------
        db_path : str
            Path to the SQLite database file. If the file doesn't exist,
            it will be created automatically.
        """
        self.db_path = db_path
        self._conn = None
        self._connect()

    def _connect(self):
        """Establish database connection and create table if needed."""
        try:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute(CREATE_TABLE_SQL)
            self._conn.commit()
        except sqlite3.Error as e:
            raise RuntimeError(f"Could not initialize database: {e}")

    def close(self):
        """Close the database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None

    def init(self):
        """Alias for _connect - called by CLI init command."""
        self._connect()

    def insert_run(self, run_record: dict) -> str:
        """
        Insert a run record into the database.

        Parameters
        ----------
        run_record : dict
            Dictionary with run data. Expected keys:
            - run_id: str (unique identifier)
            - task_name: str
            - input_hash: str
            - input_path: str
            - output: str (JSON or text)
            - score: float (optional)
            - notes: str (optional)
            - timestamp: str (ISO format, optional)
            - model_version: str (optional)

        Returns
        -------
        str
            The run_id that was inserted.
        """
        try:
            # Generate run_id if not provided
            run_id = run_record.get("run_id")
            if run_id is None:
                run_id = stable_hash(
                    f"{datetime.utcnow().isoformat()}{hash(str(run_record))}"
                )[:12]

            # Ensure timestamp is set
            if run_record.get("timestamp") is None:
                run_record["timestamp"] = datetime.utcnow().isoformat() + "Z"

            # Execute insert
            cursor = self._conn.execute(
                INSERT_SQL,
                {
                    "run_id": run_id,
                    "task_name": run_record.get("task_name", "unknown"),
                    "input_hash": run_record.get("input_hash", ""),
                    "input_path": run_record.get("input_path", ""),
                    "output": json.dumps(run_record.get("output", "")) if run_record.get("output") else "",
                    "score": run_record.get("score", None),
                    "notes": run_record.get("notes", ""),
                    "timestamp": run_record.get("timestamp", datetime.utcnow().isoformat() + "Z"),
                    "model_version": run_record.get("model_version", ""),
                },
            )
            self._conn.commit()
            return run_id
        except sqlite3.Error as e:
            raise RuntimeError(f"Could not insert run record: {e}")

    def get_run(self, run_id: str) -> dict | None:
        """
        Retrieve a run record by ID.

        Parameters
        ----------
        run_id : str
            The unique run identifier.

        Returns
        -------
        dict or None
            The run record dictionary, or None if not found.
        """
        try:
            cursor = self._conn.execute(SELECT_SQL, {"run_id": run_id})
            row = cursor.fetchone()
            if row is None:
                return None

            # Convert row to dict using column names
            # SQLite returns tuples; we need column names
            col_names = [description[0] for description in cursor.description]
            run_dict = dict(zip(col_names, row))

            # Parse output JSON if present
            if run_dict.get("output"):
                try:
                    run_dict["output"] = json.loads(run_dict["output"])
                except json.JSONDecodeError:
                    pass  # Keep as string if not valid JSON

            return run_dict
        except sqlite3.Error as e:
            raise RuntimeError(f"Could not retrieve run record: {e}")

    def list_runs(self, limit: int | None = None, task_filter: str | None = None) -> list[dict]:
        """
        List run records, optionally filtered by task and/or limited.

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
        try:
            # Build query based on filters
            sql = LIST_SQL
            params = {}

            if task_filter:
                sql = "SELECT run_id, task_name, score, timestamp FROM runs WHERE task_name = :task_name ORDER BY timestamp DESC"
                params["task_name"] = task_filter

            cursor = self._conn.execute(sql, params)
            rows = cursor.fetchall()

            # Convert to dicts
            col_names = [description[0] for description in cursor.description]
            runs = []
            for row in rows:
                run_dict = dict(zip(col_names, row))
                # Parse output JSON
                if run_dict.get("output"):
                    try:
                        run_dict["output"] = json.loads(run_dict["output"])
                    except json.JSONDecodeError:
                        pass
                runs.append(run_dict)

            # Apply limit if specified
            if limit is not None:
                runs = runs[:limit]

            return runs
        except sqlite3.Error as e:
            raise RuntimeError(f"Could not list runs: {e}")

    def delete_run(self, run_id: str) -> bool:
        """
        Delete a run record by ID.

        Parameters
        ----------
        run_id : str
            The unique run identifier to delete.

        Returns
        -------
        bool
            True if deleted, False if not found.
        """
        try:
            cursor = self._conn.execute("DELETE FROM runs WHERE run_id = :run_id", {"run_id": run_id})
            self._conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as e:
            raise RuntimeError(f"Could not delete run record: {e}")


class RunRecord:
    """
    Data class representing a single evaluation run record.

    Attributes correspond to the fields stored in the ledger database.
    The class name may appear as RunRecord, run_record, or RunRecord in
    different contexts.

    Example attribute names:
    - run_id: str
    - task_name: str
    - input_hash: str
    - input_path: str
    - output: dict or str
    - score: float or None
    - notes: str or None
    - timestamp: str (ISO format)
    - model_version: str or None
    """

    def __init__(
        self,
        run_id: str,
        task_name: str,
        input_hash: str,
        input_path: str | None = None,
        output: str | dict | None = None,
        score: float | None = None,
        notes: str | None = None,
        timestamp: str | None = None,
        model_version: str | None = None,
    ):
        self.run_id = run_id
        self.task_name = task_name
        self.input_hash = input_hash
        self.input_path = input_path
        self.output = output if output else ""
        self.score = score
        self.notes = notes if notes else ""
        self.timestamp = timestamp or datetime.utcnow().isoformat() + "Z"
        self.model_version = model_version or ""

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization/DB insertion."""
        return {
            "run_id": self.run_id,
            "task_name": self.task_name,
            "input_hash": self.input_hash,
            "input_path": self.input_path,
            "output": self.output,
            "score": self.score,
            "notes": self.notes,
            "timestamp": self.timestamp,
            "model_version": self.model_version,
        }

    def to_summary(self) -> dict:
        """Return a summary dictionary with key fields."""
        return {
            "run_id": self.run_id,
            "task_name": self.task_name,
            "score": self.score,
            "timestamp": self.timestamp,
        }