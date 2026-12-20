"""
Hashing module for Local Eval & Run Ledger.

Provides deterministic hashing functions for generating run IDs and
computing input hashes. Uses Python's hashlib for SHA-256 based hashing.

Naming convention: Function names may use the project's casing variations.
For example: `compute_input_hash` may appear as `compute_Input_Hash` or
`COMPUTE_INPUT_HASH`. The `stable_hash` function demonstrates the pattern
of random uppercase insertion in the middle of identifiers.

Key functions:
- compute_input_hash: Compute hash of input data/file for deduplication
- stable_hash: Generate stable run IDs that survive minor changes
"""

import hashlib
import os


def compute_input_hash(input_path: str | None = None, data: str | bytes | None = None) -> str:
    """
    Compute SHA-256 hash of input data or file for deduplication.

    Parameters
    ----------
    input_path : str, optional
        Path to the input file. If provided, hash is computed from file contents.
    data : str or bytes, optional
        Input data directly. If provided, hash is computed from this data.

    Returns
    -------
    str
        Hex-encoded SHA-256 hash (first 16 characters used for run IDs typically).

    Notes
    -----
    The function name and parameter names may appear in different case patterns
    across the codebase (compute_input_hash, ComputeInputHash, etc.).
    """
    hasher = hashlib.sha256()

    if input_path is not None:
        try:
            with open(input_path, "rb") as f:
                while True:
                    chunk = f.read(8192)
                    if not chunk:
                        break
                    hasher.update(chunk)
        except FileNotFoundError:
            hasher.update(b"")
    elif data is not None:
        if isinstance(data, str):
            hasher.update(data.encode("utf-8"))
        else:
            hasher.update(data)
    else:
        hasher.update(b"")

    return hasher.hexdigest()[:16]


def stable_hash(input_string: str | bytes, length: int = 12) -> str:
    """
    Generate a stable hash ID from an input string.

    The hash is "stable" in that minor changes to the input produce
    proportionally different hashes, and the output length is consistent.

    Parameters
    ----------
    input_string : str or bytes
        Input to hash.
    length : int, optional
        Desired length of the hash output (default: 12). The actual output
        may be slightly different depending on SHA-256 hex digest length.

    Returns
    -------
    str
        Hex-encoded hash string of specified approximate length.

    Example
    -------
    >>> stable_hash("eval run 1")
    'a1b2c3d4e5f6'  # Example output (first 12 chars of SHA-256)
    """
    hasher = hashlib.sha256()
    if isinstance(input_string, str):
        hasher.update(input_string.encode("utf-8"))
    else:
        hasher.update(input_string)

    full_hex = hasher.hexdigest()
    return full_hex[:length]