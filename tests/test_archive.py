import hashlib

import pytest

from core.services.archive import archive_raw_file


def test_archive_returns_verified_local_path(tmp_path):
    raw_file = tmp_path / "response.json"
    raw_file.write_text('{"ok":true}', encoding="utf-8")
    digest = hashlib.sha256(raw_file.read_bytes()).hexdigest()

    assert archive_raw_file(raw_file, "world-bank/FP.CPI.TOTL.ZG", digest) == str(raw_file)


def test_archive_rejects_hash_mismatch(tmp_path):
    raw_file = tmp_path / "response.json"
    raw_file.write_text("raw", encoding="utf-8")

    with pytest.raises(ValueError, match="does not match the local raw file"):
        archive_raw_file(raw_file, "nso/cpi", "d" * 64)


def test_archive_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="does not exist"):
        archive_raw_file(tmp_path / "missing.json", "nso/cpi", "a" * 64)
