"""Local raw-response archive helper.

Raw source files are retained in RAW_DATA_DIR. GitHub Actions also uploads
temporary run artifacts; durable object storage is intentionally not configured.
"""
from __future__ import annotations

import hashlib
from pathlib import Path


def archive_raw_file(path: str | Path, source_key: str, sha256: str) -> str:
    """Verify a locally archived raw file and return its path.

    source_key is retained for a stable ingestion-command call contract.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Raw archive file does not exist: {file_path}")

    expected = sha256.lower()
    if len(expected) != 64 or any(character not in "0123456789abcdef" for character in expected):
        raise ValueError("sha256 must be a 64-character hexadecimal digest")

    actual = hashlib.sha256(file_path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError("provided SHA-256 does not match the local raw file")

    return str(file_path)
