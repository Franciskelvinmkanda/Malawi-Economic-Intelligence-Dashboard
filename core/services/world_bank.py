"""World Bank Indicators API v2 client and deterministic response parser."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from email.utils import parsedate_to_datetime
from typing import Any
import hashlib
import json
import time

import requests

BASE_URL = "https://api.worldbank.org/v2"
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class ParsedObservation:
    period_start: date
    period_end: date
    value: Decimal | None
    source_status: str


@dataclass(frozen=True)
class ParsedResponse:
    observations: list[ParsedObservation]
    raw_hash: str
    rejected_period_rows: int = 0
    rejected_numeric_rows: int = 0


class WorldBankClient:
    def __init__(
        self,
        timeout: int = 30,
        per_page: int = 1000,
        session: requests.Session | None = None,
        max_retries: int = 5,
        backoff_seconds: float = 2.0,
        max_backoff_seconds: float = 60.0,
    ):
        if timeout <= 0 or per_page <= 0 or max_retries < 1:
            raise ValueError("timeout, per_page and max_retries must be positive")
        if backoff_seconds < 0 or max_backoff_seconds < 0:
            raise ValueError("backoff values cannot be negative")
        self.timeout = timeout
        self.per_page = per_page
        self.session = session or requests.Session()
        headers = getattr(self.session, "headers", None)
        if headers is not None:
            headers.update({
                "Accept": "application/json",
                "User-Agent": "Malawi-Economic-Intelligence-Dashboard/1.0 (data-ingestion)",
            })
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.max_backoff_seconds = max_backoff_seconds
        self.response_pages: list[Any] = []
        self.provider_updated_at: datetime | None = None

    @staticmethod
    def _parse_provider_timestamp(value: Any) -> datetime | None:
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    def _request_page(self, url: str, params: dict[str, Any]) -> requests.Response:
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException:
                if attempt + 1 == self.max_retries:
                    raise
                delay = min(self.backoff_seconds * (2**attempt), self.max_backoff_seconds)
                time.sleep(delay)
                continue

            status = getattr(response, "status_code", 200)
            if status in RETRYABLE_STATUS_CODES:
                if attempt + 1 == self.max_retries:
                    response.raise_for_status()
                retry_after = getattr(response, "headers", {}).get("Retry-After")
                delay = None
                if retry_after:
                    try:
                        delay = float(retry_after)
                    except (TypeError, ValueError):
                        try:
                            retry_at = parsedate_to_datetime(retry_after)
                            if retry_at.tzinfo is None:
                                retry_at = retry_at.replace(tzinfo=timezone.utc)
                            delay = (retry_at - datetime.now(timezone.utc)).total_seconds()
                        except (TypeError, ValueError, OverflowError):
                            delay = None
                fallback_delay = self.backoff_seconds * (2**attempt)
                time.sleep(max(0, min(delay if delay is not None else fallback_delay, self.max_backoff_seconds)))
                continue

            response.raise_for_status()
            return response
        raise RuntimeError("World Bank request exhausted retries")

    def fetch_indicator(self, country_code: str, indicator_code: str) -> list[Any]:
        """Fetch all API pages, retrying transient failures and rate limits."""
        if not country_code or not indicator_code:
            raise ValueError("country_code and indicator_code are required")
        page = 1
        total_pages = 1
        all_records: list[Any] = []
        self.response_pages = []
        self.provider_updated_at = None
        url = f"{BASE_URL}/country/{country_code}/indicator/{indicator_code}"

        while page <= total_pages:
            response = self._request_page(
                url,
                {"format": "json", "source": 2, "per_page": self.per_page, "page": page},
            )
            payload = response.json()
            if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
                raise ValueError(f"Unexpected World Bank response for {indicator_code}")
            metadata = payload[0] or {}
            if not isinstance(metadata, dict):
                raise ValueError(f"Unexpected World Bank metadata for {indicator_code}")
            try:
                reported_pages = int(metadata.get("pages") or 1)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid pagination metadata for {indicator_code}") from exc
            if reported_pages < 0:
                raise ValueError(f"Invalid page count for {indicator_code}")
            # Some empty provider responses report zero pages; the current page is still archived.
            total_pages = max(reported_pages, page)
            self.response_pages.append(payload)
            updated_at = self._parse_provider_timestamp(metadata.get("lastupdated"))
            if updated_at and (self.provider_updated_at is None or updated_at > self.provider_updated_at):
                self.provider_updated_at = updated_at
            all_records.extend(payload[1])
            page += 1
        return all_records


def parse_world_bank_response(records: list[dict[str, Any]], raw_bytes: bytes) -> ParsedResponse:
    """Parse annual rows without filling missing periods or inventing values."""
    parsed: list[ParsedObservation] = []
    rejected_period_rows = 0
    rejected_numeric_rows = 0

    for row in records:
        if not isinstance(row, dict):
            rejected_period_rows += 1
            continue
        year = str(row.get("date", ""))
        if len(year) != 4 or not year.isdigit():
            rejected_period_rows += 1
            continue
        try:
            period_start = date(int(year), 1, 1)
            period_end = date(int(year), 12, 31)
        except ValueError:
            rejected_period_rows += 1
            continue

        raw_value = row.get("value")
        try:
            value = None if raw_value is None else Decimal(str(raw_value))
        except (InvalidOperation, ValueError):
            rejected_numeric_rows += 1
            continue
        if value is not None and not value.is_finite():
            rejected_numeric_rows += 1
            continue

        parsed.append(
            ParsedObservation(
                period_start,
                period_end,
                value,
                str(row.get("obs_status") or "").strip(),
            )
        )

    parsed.sort(key=lambda item: item.period_start)
    if len({item.period_start for item in parsed}) != len(parsed):
        raise ValueError("Duplicate annual periods returned by provider")

    return ParsedResponse(
        observations=parsed,
        raw_hash=hashlib.sha256(raw_bytes).hexdigest(),
        rejected_period_rows=rejected_period_rows,
        rejected_numeric_rows=rejected_numeric_rows,
    )


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
