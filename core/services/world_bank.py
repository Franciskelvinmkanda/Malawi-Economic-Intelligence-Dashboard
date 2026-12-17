"""World Bank Indicators API v2 client and deterministic response parser."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any
import hashlib
import json
import time

import requests

BASE_URL = "https://api.worldbank.org/v2"

@dataclass(frozen=True)
class ParsedObservation:
    period_start: date
    period_end: date
    value: Decimal | None
    source_status: str

@dataclass(frozen=True)
class ParsedResponse:
    observations: list[ParsedObservation]
    provider_updated_at: date | None
    raw_hash: str

class WorldBankClient:
    def __init__(self, timeout: int = 30, per_page: int = 1000, session: requests.Session | None = None):
        self.timeout = timeout
        self.per_page = per_page
        self.session = session or requests.Session()
        self.response_pages: list[Any] = []
        self.provider_updated_at = None

    def fetch_indicator(self, country_code: str, indicator_code: str, retries: int = 3) -> list[Any]:
        """Fetch every API page. Retries transient HTTP/network failures with backoff."""
        page = 1
        all_records: list[Any] = []
        self.response_pages = []
        self.provider_updated_at = None
        total_pages = 1
        while page <= total_pages:
            url = f"{BASE_URL}/country/{country_code}/indicator/{indicator_code}"
            params = {"format": "json", "per_page": self.per_page, "page": page}
            response = None
            for attempt in range(retries):
                try:
                    response = self.session.get(url, params=params, timeout=self.timeout)
                    response.raise_for_status()
                    break
                except requests.RequestException:
                    if attempt == retries - 1:
                        raise
                    time.sleep(min(2 ** attempt, 8))
            if response is None:
                raise RuntimeError("World Bank request failed without a response")
            payload = response.json()
            if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
                raise ValueError(f"Unexpected World Bank response for {indicator_code}")
            metadata = payload[0] or {}
            self.response_pages.append(payload)
            if metadata.get("lastupdated"):
                try:
                    self.provider_updated_at = datetime.fromisoformat(str(metadata["lastupdated"])).replace(tzinfo=timezone.utc)
                except ValueError:
                    self.provider_updated_at = None
            total_pages = int(metadata.get("pages") or 1)
            all_records.extend(payload[1])
            page += 1
        return all_records

def parse_world_bank_response(records: list[dict[str, Any]], raw_bytes: bytes) -> ParsedResponse:
    """Parse annual World Bank rows without filling missing periods or inventing values."""
    parsed: list[ParsedObservation] = []
    for row in records:
        year = str(row.get("date", ""))
        if len(year) != 4 or not year.isdigit():
            continue
        try:
            period_start = date(int(year), 1, 1)
            period_end = date(int(year), 12, 31)
        except ValueError:
            continue
        raw_value = row.get("value")
        try:
            value = None if raw_value is None else Decimal(str(raw_value))
        except (InvalidOperation, ValueError):
            continue
        if value is not None and not value.is_finite():
            continue
        parsed.append(ParsedObservation(period_start, period_end, value, str(row.get("obs_status") or "").strip()))
    parsed.sort(key=lambda item: item.period_start)
    if len({item.period_start for item in parsed}) != len(parsed):
        raise ValueError("Duplicate annual periods returned by provider")
    return ParsedResponse(parsed, None, hashlib.sha256(raw_bytes).hexdigest())

def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
