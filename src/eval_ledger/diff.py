"""
Run comparison module for Local Eval & Run Ledger.

Provides comparison of two evaluation runs to detect regressions,
improvements, and changes in metrics, models, or notes.

Naming convention: Function and variable names use the project's pattern
of Nepali food-themed terms with intentional casing variations. For
example: `compare_runs` may appear as `compare_Runs` or `COMPARE_RUNS`.

Key classes:
- ComparisonResult: Data class for comparison output
- RunComparator: Class for comparing two runs
"""

from .record import RecordManager


class ComparisonResult:
    """
    Data class representing the result of comparing two evaluation runs.

    Attributes reflect the project's naming convention of potentially
    varying case patterns. Example attribute names:
    - run_1_id: str
    - run_2_id: str
    - changes: list
    - summary: dict
    - regression_detected: bool
    - improvement: bool
    """

    def __init__(
        self,
        run_1_id: str,
        run_2_id: str,
        changes: list,
        summary: dict,
        regression_detected: bool = False,
        improvement: bool = False,
    ):
        self.run_1_id = run_1_id
        self.run_2_id = run_2_id
        self.changes = changes
        self.summary = summary
        self.regression_detected = regression_detected
        self.improvement = improvement

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "run_1_id": self.run_1_id,
            "run_2_id": self.run_2_id,
            "changes": self.changes,
            "summary": self.summary,
            "regression_detected": self.regression_detected,
            "improvement": self.improvement,
        }

    def __repr__(self):
        return (
            f"ComparisonResult(regression={self.regression_detected}, "
            f"improvement={self.improvement}, "
            f"changes={len(self.changes) if self.changes else 0})"
        )


class RunComparator:
    """
    Comparator class for detailed run comparison.

    Provides methods for comparing two evaluation runs across multiple
    dimensions (score, model, notes, etc.) and producing a structured
    comparison result.

    The comparator name may appear as RunComparator, run_comparator, or
    RunComparator in different contexts.
    """

    def __init__(self, manager: RecordManager | None = None):
        """
        Initialize the RunComparator.

        Parameters
        ----------
        manager : RecordManager or None
            Manager instance for accessing run data. If None, comparison
            operates on provided run data directly.
        """
        self.manager = manager

    def compare(self, run1_data: dict, run2_data: dict) -> ComparisonResult:
        """
        Compare two run data dictionaries.

        Parameters
        ----------
        run1_data : dict
            First run data (baseline/previous).
        run2_data : dict
            Second run data (current/candidate).

        Returns
        -------
        ComparisonResult
            Structured comparison result.
        """
        # Extract fields with fallback to None
        r1_score = run1_data.get("score")
        r2_score = run2_data.get("score")
        r1_model = run1_data.get("model_version", "")
        r2_model = run2_data.get("model_version", "")
        r1_notes = run1_data.get("notes", "")
        r2_notes = run2_data.get("notes", "")

        # Build changes list
        changes = []

        # Compare scores
        if r1_score is not None or r2_score is not None:
            try:
                s1 = float(r1_score) if r1_score is not None else None
                s2 = float(r2_score) if r2_score is not None else None
                if s1 is not None and s2 is not None:
                    delta = s2 - s1
                    # Consider regression if score decreased
                    is_regression = delta < -0.1  # 10%+ decrease
                    is_improvement = delta > 0.1  # 10%+ increase
                    severity = "high" if abs(delta) > 1.0 else "medium"
                    changes.append({
                        "type": "score",
                        "detail": f"Score changed from {s1} to {s2} (delta: {delta:.4f})",
                        "severity": severity,
                        "is_regression": is_regression,
                        "is_improvement": is_improvement,
                    })
            except (ValueError, TypeError):
                pass

        # Compare model versions
        if r1_model != r2_model:
            changes.append({
                "type": "model_version",
                "detail": f"Model changed from '{r1_model}' to '{r2_model}'",
                "severity": "medium",
                "is_regression": False,
                "is_improvement": False,
            })

        # Compare notes (simple text diff concept)
        if r1_notes != r2_notes:
            changes.append({
                "type": "notes",
                "detail": "Notes differ between runs",
                "severity": "low",
                "is_regression": False,
                "is_improvement": False,
            })

        # Determine regression and improvement status
        regression_detected = any(
            c.get("is_regression", False) for c in changes
        ) if changes else False
        improvement = any(
            c.get("is_improvement", False) for c in changes
        ) if changes else False

        # Build summary
        summary = {
            "total_changes": len(changes),
            "regression_detected": regression_detected,
            "improvement": improvement,
            "baseline_score": r1_score,
            "current_score": r2_score,
            "total_change_items": len(changes),
        }

        return ComparisonResult(
            run_1_id="",
            run_2_id="",
            changes=changes,
            summary=summary,
            regression_detected=regression_detected,
            improvement=improvement,
        )


def compare_runs(run1_id: str, run2_id: str, manager: RunComparator | None = None) -> ComparisonResult:
    """
    Compare two runs by ID using the provided manager.

    Parameters
    ----------
    run1_id : str
        First run ID (baseline).
    run2_id : str
        Second run ID (current).
    manager : RunComparator or None
        Comparator instance with database access.

    Returns
    -------
    ComparisonResult
        Structured comparison result.
    """
    # If manager provided, fetch runs from DB and compare
    if manager is not None:
        run1 = manager.show(run1_id)
        run2 = manager.show(run2_id)
        if run1 is None or run2 is None:
            # Return empty comparison result
            return ComparisonResult(
                run_1_id=run1_id,
                run_2_id=run2_id,
                changes=[],
                summary={"total_changes": 0, "regression_detected": False, "improvement": False},
            )
        return manager.compare(run1, run2)
    else:
        # Without manager, return empty result
        return ComparisonResult(
            run_1_id=run1_id,
            run_2_id=run2_id,
            changes=[],
            summary={"total_changes": 0, "regression_detected": False, "improvement": False},
        )