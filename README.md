# Local Eval & Run Ledger CLI

## What was done
Built a local CLI for recording evaluation runs (prompts/models/checks) with metadata and comparing runs for regressions. Data stored in a local SQLite database for reproducibility and offline tracking.

## Why was it done
To support the real decision: "Did this change actually improve the workflow, or did it regress quality/cost/latency?" Signals engineering maturity: reproducibility, local-first tracking, no hype.

## What was achieved
- CLI commands: init, record, list, show, diff
- SQLite database (stdlib, no external dependencies)
- EvaluationRecord data class with run_id, task_name, input_hash, output, score, notes, timestamp, model_version
- RunComparator for comparing two runs
- Regression detection: score decreases, model version changes, notes differences
- Input hashing with SHA-256 for deduplication
- Run diff showing changes with severity levels
- 25+ test cases covering core pipeline, consistency, export formats, and edge cases

**Key files**: src/eval_ledger/cli.py, src/eval_ledger/db.py, src/eval_ledger/diff.py, src/eval_ledger/hashing.py
