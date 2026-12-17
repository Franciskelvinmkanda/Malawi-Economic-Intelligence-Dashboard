from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib

import pytest
import requests

from core.services.world_bank import WorldBankClient, canonical_json_bytes, parse_world_bank_response


def test_parser_preserves_null_and_annual_frequency():
    rows = [{"date": "2022", "value": "25.5", "obs_status": ""}, {"date": "2023", "value": None, "obs_status": ""}, {"date": "not-a-year", "value": "1"}]
    raw = canonical_json_bytes(rows)
    result = parse_world_bank_response(rows, raw)
    assert len(result.observations) == 2
    assert result.observations[0].period_start == date(2022, 1, 1)
    assert result.observations[0].period_end == date(2022, 12, 31)
    assert result.observations[0].value == Decimal("25.5")
    assert result.observations[1].value is None
    assert result.rejected_period_rows == 1
    assert result.rejected_numeric_rows == 0
    assert result.raw_hash == hashlib.sha256(raw).hexdigest()


def test_parser_sorts_observations_and_rejects_duplicate_periods():
    rows = [{"date": "2023", "value": 3}, {"date": "2021", "value": 1}]
    result = parse_world_bank_response(rows, b"[]")
    assert [x.period_start.year for x in result.observations] == [2021, 2023]
    with pytest.raises(ValueError, match="Duplicate annual periods"):
        parse_world_bank_response([{"date": "2022", "value": 1}, {"date": "2022", "value": 2}], b"[]")


def test_parser_reports_invalid_numeric_rows_instead_of_silently_dropping_them():
    rows = [{"date": "2020", "value": "not-numeric"}, {"date": "2021", "value": "NaN"}]
    result = parse_world_bank_response(rows, b"[]")
    assert result.observations == []
    assert result.rejected_numeric_rows == 2


class FakeResponse:
    def __init__(self, payload, status_code=200, headers=None):
        self.payload = payload
        self.status_code = status_code
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self):
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append((url, params, timeout))
        page = params["page"]
        return FakeResponse([{"pages": 2}, [{"date": str(2020 + page), "value": page}]])


def test_client_fetches_all_pages():
    session = FakeSession()
    rows = WorldBankClient(session=session, per_page=1).fetch_indicator("MWI", "FP.CPI.TOTL.ZG")
    assert len(rows) == 2
    assert [call[1]["page"] for call in session.calls] == [1, 2]
    assert all(call[1]["format"] == "json" for call in session.calls)


def test_client_rejects_unexpected_payload():
    class BadSession:
        def get(self, *args, **kwargs):
            return FakeResponse({"error": "bad response"})

    with pytest.raises(ValueError, match="Unexpected World Bank response"):
        WorldBankClient(session=BadSession()).fetch_indicator("MWI", "bad")


def test_client_retries_transient_network_error_and_parses_provider_timestamp(monkeypatch):
    class RetrySession:
        def __init__(self):
            self.calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1:
                raise requests.ConnectionError("temporary network issue")
            return FakeResponse([{"pages": 1, "lastupdated": "2025-11-30T12:00:00+02:00"}, [{"date": "2024", "value": 4}]])

    session = RetrySession()
    monkeypatch.setattr("core.services.world_bank.time.sleep", lambda _: None)
    client = WorldBankClient(session=session)
    rows = client.fetch_indicator("MWI", "FP.CPI.TOTL.ZG")
    assert len(rows) == 1
    assert session.calls == 2
    assert client.provider_updated_at == datetime(2025, 11, 30, 10, 0, tzinfo=timezone.utc)


def test_client_retries_rate_limit_and_honours_retry_after(monkeypatch):
    class RateLimitSession:
        def __init__(self):
            self.calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1:
                return FakeResponse({}, status_code=429, headers={"Retry-After": "2"})
            return FakeResponse([{"pages": 1}, [{"date": "2024", "value": 4}]])

    delays = []
    monkeypatch.setattr("core.services.world_bank.time.sleep", delays.append)
    session = RateLimitSession()
    rows = WorldBankClient(session=session).fetch_indicator("MWI", "FP.CPI.TOTL.ZG")
    assert len(rows) == 1
    assert session.calls == 2
    assert delays == [2.0]


def test_client_does_not_retry_non_transient_client_errors(monkeypatch):
    class NotFoundSession:
        def __init__(self):
            self.calls = 0

        def get(self, *args, **kwargs):
            self.calls += 1
            return FakeResponse({}, status_code=404)

    monkeypatch.setattr("core.services.world_bank.time.sleep", lambda _: None)
    session = NotFoundSession()
    with pytest.raises(requests.HTTPError):
        WorldBankClient(session=session).fetch_indicator("MWI", "missing")
    assert session.calls == 1

def test_client_accepts_empty_provider_response_with_zero_pages():
    class EmptySession:
        def get(self, *args, **kwargs):
            return FakeResponse([{"pages": 0}, []])

    client = WorldBankClient(session=EmptySession())
    assert client.fetch_indicator("MWI", "FP.CPI.TOTL.ZG") == []
    assert len(client.response_pages) == 1

