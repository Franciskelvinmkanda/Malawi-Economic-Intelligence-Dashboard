"""Optional durable raw-response archive backed by Cloudflare R2 (S3-compatible)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path


def archive_raw_file(path: str | Path, source_key: str, sha256: str) -> str:
    """Archive a raw file and return its durable URI, or its local path when R2 is unset.

    R2 is enabled by setting R2_BUCKET. If enabled, all credentials are required
    and upload integrity is checked before the caller records the archive URI.
    """
    file_path = Path(path)
    bucket = os.getenv("R2_BUCKET", "").strip()
    if not bucket:
        return str(file_path)

    account_id = os.getenv("R2_ACCOUNT_ID", "").strip()
    access_key_id = os.getenv("R2_ACCESS_KEY_ID", "").strip()
    secret_access_key = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
    missing = [
        name for name, value in (
            ("R2_ACCOUNT_ID", account_id),
            ("R2_ACCESS_KEY_ID", access_key_id),
            ("R2_SECRET_ACCESS_KEY", secret_access_key),
        ) if not value
    ]
    if missing:
        raise RuntimeError("R2_BUCKET is set but required R2 configuration is missing: " + ", ".join(missing))
    if not file_path.is_file():
        raise FileNotFoundError(f"Raw archive file does not exist: {file_path}")
    if len(sha256) != 64 or any(character not in "0123456789abcdef" for character in sha256.lower()):
        raise ValueError("sha256 must be a 64-character hexadecimal digest")
    local_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
    if local_hash != sha256.lower():
        raise ValueError("provided SHA-256 does not match the local raw file")

    safe_source_key = "/".join(part for part in source_key.strip("/").split("/") if part)
    if not safe_source_key or any(part in {".", ".."} for part in safe_source_key.split("/")):
        raise ValueError("source_key must be a non-empty relative object-key path")

    try:
        import boto3
    except ImportError as exc:
        raise RuntimeError("R2 archiving is enabled but boto3 is not installed") from exc

    client = boto3.client(
        "s3",
        endpoint_url=f"https://{account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=access_key_id,
        aws_secret_access_key=secret_access_key,
        region_name="auto",
    )

    object_key = f"meid/raw/{safe_source_key}/{file_path.name}"
    client.upload_file(
        str(file_path),
        bucket,
        object_key,
        ExtraArgs={"Metadata": {"sha256": sha256.lower()}},
    )
    metadata = client.head_object(Bucket=bucket, Key=object_key)
    if metadata.get("ContentLength") != file_path.stat().st_size:
        raise RuntimeError("R2 archive verification failed: uploaded object size does not match local file")
    stored_hash = (metadata.get("Metadata") or {}).get("sha256", "").lower()
    if stored_hash != sha256.lower():
        raise RuntimeError("R2 archive verification failed: SHA-256 metadata does not match")

    response = client.get_object(Bucket=bucket, Key=object_key)
    body = response["Body"]
    try:
        downloaded_hash = hashlib.sha256(body.read()).hexdigest()
    finally:
        close = getattr(body, "close", None)
        if close:
            close()
    if downloaded_hash != sha256.lower():
        raise RuntimeError("R2 archive verification failed: downloaded object SHA-256 does not match")

    return f"s3://{bucket}/{object_key}"
