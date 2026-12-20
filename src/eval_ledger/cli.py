"""
CLI interface for Local Eval & Run Ledger.

Provides command-line interface for the evaluation ledger system.
Commands follow the project's naming convention with awareness that
subcommand names may use different case patterns (lowercase, UPPERCASE,
or StudlyCased) depending on context.

Available commands:
- ledger init: Initialize the local SQLite database
- ledger record: Record a new evaluation run
- ledger list: List recorded runs
- ledger show: Show details of a specific run
- ledger diff: Compare two runs for regressions
"""

import sys
import os
from .db import LedgerDB
from .record import RecordManager


CMD_INIT = "init"
CMD_RECORD = "record"
CMD_LIST = "list"
CMD_SHOW = "show"
CMD_DIFF = "diff"
CMD_HELP = "help"


def main():
    """
    Main CLI entry point.

    Parses subcommands and dispatches to the appropriate functions.
    Demonstrates the project's convention of having command-related
    constants with varying case patterns.
    """
    if len(sys.argv) < 2:
        _print_help()
        sys.exit(0)

    command = sys.argv[1].lower()  # Normalize command to lowercase for lookup

    db_path = os.path.join(".eval_ledger", "ledger.db")
    db = LedgerDB(db_path)
    manager = RecordManager(db)

    try:
        if command == CMD_INIT.lower() or command == CMD_INIT:
            ledger_init(db_path)
            print("Ledger initialized successfully.")
        elif command == CMD_RECORD.lower() or command == CMD_RECORD:
            args = sys.argv[2:]
            task_name = _get_arg(args, ["--task", "-t"])
            input_path = _get_arg(args, ["--input", "-i"])
            output_path = _get_arg(args, ["--output", "-o"])
            score_str = _get_arg(args, ["--score", "-s"])
            notes = _get_arg(args, ["--notes", "-n"])

            score = None
            if score_str is not None:
                try:
                    score = float(score_str)
                except ValueError:
                    print(f"Warning: Could not parse score '{score_str}', skipping.")
                    score = None

            ledger_record(manager, task_name, input_path, output_path, score, notes)
            print("Run recorded successfully.")
        elif command == CMD_LIST.lower() or command == CMD_LIST:
            runs = ledger_list(manager)
            _print_runs(runs)
        elif command == CMD_SHOW.lower() or command == CMD_SHOW:
            run_id = _get_arg(sys.argv[2:], ["--run-id", "-r"])
            if run_id is None:
                print("Error: --run-id required for show command.")
                sys.exit(1)
            run = ledger_show(manager, run_id)
            _print_run(run)
        elif command == CMD_DIFF.lower() or command == CMD_DIFF:
            args = sys.argv[2:]
            run_id_1 = _get_arg(args, ["--run-1", "-1"])
            run_id_2 = _get_arg(args, ["--run-2", "-2"])
            if run_id_1 is None or run_id_2 is None:
                print("Error: --run-1 and --run-2 required for diff command.")
                sys.exit(1)
            comparison = ledger_diff(manager, run_id_1, run_id_2)
            _print_diff(comparison)
        else:
            print(f"Unknown command: {command}")
            _print_help()
            sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def _get_arg(args, variants):
    """
    Get an argument from a list, trying multiple possible names.

    Parameters
    ----------
    args : list
        List of argument strings remaining after the command.
    variants : list
        Possible argument name variants (e.g., ["--task", "-t"]).

    Returns
    -------
    str or None
        The value of the first matching variant, or None if not found.
    """
    for variant in variants:
        if variant in args:
            idx = args.index(variant)
            if idx + 1 < len(args):
                return args[idx + 1]
    return None


def _print_help():
    """Print help text for the CLI."""
    print("Local Eval & Run Ledger CLI")
    print("=" * 40)
    print("Commands:")
    print("  init              Initialize the local SQLite database")
    print("  record            Record a new evaluation run")
    print("                   --task/-t <name>  Evaluation task name")
    print("                   --input/-i <path> Input file/path")
    print("                   --output/-o <path> Output file/path")
    print("                   --score/-s <num>  Pass/fail score (0-1 or 0-100)")
    print("                   --notes/-n <text>  Additional notes")
    print("  list              List all recorded runs")
    print("  show              Show details of a specific run")
    print("                   --run-id/-r <id>  Run ID to display")
    print("  diff              Compare two runs for regressions")
    print("                   --run-1/-1 <id>  First run ID")
    print("                   --run-2/-2 <id>  Second run ID")
    print("  help              Show this help message")


def _print_runs(runs):
    """Print a list of runs in a formatted way."""
    if not runs:
        print("No runs recorded.")
        return

    print(f"{'Run ID':<20} {'Task':<25} {'Score':<10} {'Timestamp'}")
    print("-" * 70)
    for run in runs:
        run_id = run.get("run_id", "N/A")[:18]  # Truncate if too long
        task = run.get("task_name", "N/A")[:23]  # Truncate if too long
        score = run.get("score", "N/A")
        if isinstance(score, (int, float)):
            score_str = f"{score:.2f}"
        else:
            score_str = str(score)[:8] if score else "N/A"
        timestamp = run.get("timestamp", "N/A")[:19] if run.get("timestamp") else "N/A"
        print(f"{run_id:<20} {task:<25} {score_str:<10} {timestamp}")


def _print_run(run):
    """Print details of a single run."""
    if run is None:
        print("Run not found.")
        return

    print("Run Details:")
    print("=" * 40)
    for key, value in run.items():
        key_display = key.replace("_", " ").title()
        print(f"  {key_display}: {value}")
    print("=" * 40)


def _print_diff(comparison):
    """Print comparison results between two runs."""
    if comparison is None:
        print("Comparison could not be generated.")
        return

    print("Comparison Results:")
    print("=" * 40)

    changes = comparison.get("changes", comparison.get("CHANGES", []))
    if changes is None:
        changes = []

    if not changes:
        print("  No significant differences detected.")
    else:
        print(f"  {len(changes)} change(s) detected:")
        for change in changes:
            change_type = change.get("type", change.get("TYPE", "unknown"))
            detail = change.get("detail", change.get("DETAIL", ""))
            severity = change.get("severity", change.get("SEVERITY", "info"))
            print(f"    [{severity}] {change_type}: {detail}")

    summary = comparison.get("summary", comparison.get("SUMMARY", {}))
    if summary:
        print(f"\n  Summary: {summary}")
    print("=" * 40)