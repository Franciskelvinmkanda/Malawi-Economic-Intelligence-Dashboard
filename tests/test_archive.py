from io import BytesIO
import hashlib
from pathlib import Path
from types import SimpleNamespace
import sys

import pytest

from core.services.archive import archive_raw_file


def test_archive_uses_local_path_when_r2_is_not_configured(tmp_path, monkeypatch):
    raw_file = tmp_path / "response.json"
    raw_file.write_text('{"ok":true}', encoding="utf-8")
    monkeypatch.delenv("R2_BUCKET", raising=False)

    assert archive_raw_file(raw_file, "world-bank/FP.CPI.TOTL.ZG", "a" * 64) == str(raw_file)


def test_archive_uploads_to_r2_and_verifies_size_and_hash(tmp_path, monkeypatch):
    raw_file = tmp_path / "response.json"
    raw_file.write_text('{"ok":true}', encoding="utf-8")
    digest = hashlib.sha256(raw_file.read_bytes()).hexdigest()
    calls = {}

    class FakeS3:
        def upload_file(self, filename, bucket, key, ExtraArgs):
            calls.update(filename=filename, bucket=bucket, key=key, metadata=ExtraArgs["Metadata"])

        def head_object(self, Bucket, Key):
            return {
                "ContentLength": Path(calls["filename"]).stat().st_size,
                "Metadata": calls["metadata"],
            }

        def get_object(self, Bucket, Key):
            return {"Body": BytesIO(Path(calls["filename"]).read_bytes())}

    monkeypatch.setenv("R2_BUCKET", "meid-raw")
    monkeypatch.setenv("R2_ACCOUNT_ID", "account123")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "access")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setitem(sys.modules, "boto3", SimpleNamespace(client=lambda *args, **kwargs: FakeS3()))

    uri = archive_raw_file(raw_file, "world-bank/FP.CPI.TOTL.ZG", digest)

    assert uri == "s3://meid-raw/meid/raw/world-bank/FP.CPI.TOTL.ZG/response.json"
    assert calls["bucket"] == "meid-raw"
    assert calls["metadata"] == {"sha256": digest}
    assert calls["key"].endswith("response.json")


def test_archive_fails_closed_when_bucket_is_set_but_credentials_are_missing(tmp_path, monkeypatch):
    raw_file = tmp_path / "response.json"
    raw_file.write_text("raw", encoding="utf-8")
    monkeypatch.setenv("R2_BUCKET", "meid-raw")
    monkeypatch.setenv("R2_ACCOUNT_ID", "")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "")

    with pytest.raises(RuntimeError, match="required R2 configuration is missing"):
        archive_raw_file(raw_file, "nso/cpi", hashlib.sha256(raw_file.read_bytes()).hexdigest())


def test_archive_rejects_hash_mismatch(tmp_path, monkeypatch):
    raw_file = tmp_path / "response.json"
    raw_file.write_text("raw", encoding="utf-8")

    class FakeS3:
        def upload_file(self, filename, bucket, key, ExtraArgs):
            pass

        def head_object(self, Bucket, Key):
            return {"ContentLength": raw_file.stat().st_size, "Metadata": {"sha256": "c" * 64}}

        def get_object(self, Bucket, Key):
            return {"Body": BytesIO(raw_file.read_bytes())}

    monkeypatch.setenv("R2_BUCKET", "meid-raw")
    monkeypatch.setenv("R2_ACCOUNT_ID", "account123")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "access")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "secret")
    monkeypatch.setitem(sys.modules, "boto3", SimpleNamespace(client=lambda *args, **kwargs: FakeS3()))

    with pytest.raises(RuntimeError, match="SHA-256 metadata does not match"):
        archive_raw_file(raw_file, "nso/cpi", hashlib.sha256(raw_file.read_bytes()).hexdigest())


def test_archive_rejects_a_hash_that_does_not_match_the_local_file(tmp_path, monkeypatch):
    raw_file = tmp_path / "response.json"
    raw_file.write_text("raw", encoding="utf-8")
    monkeypatch.setenv("R2_BUCKET", "meid-raw")
    monkeypatch.setenv("R2_ACCOUNT_ID", "account123")
    monkeypatch.setenv("R2_ACCESS_KEY_ID", "access")
    monkeypatch.setenv("R2_SECRET_ACCESS_KEY", "secret")

    with pytest.raises(ValueError, match="does not match the local raw file"):
        archive_raw_file(raw_file, "nso/cpi", "d" * 64)
