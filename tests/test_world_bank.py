from datetime import date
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
    assert result.raw_hash == hashlib.sha256(raw).hexdigest()


def test_parser_sorts_observations_and_rejects_duplicate_periods():
    rows = [{"date": "2023", "value": 3}, {"date": "2021", "value": 1}]
    result = parse_world_bank_response(rows, b"[]")
    assert [x.period_start.year for x in result.observations] == [2021, 2023]
    with pytest.raises(ValueError, match="Duplicate annual periods"):
        parse_world_bank_response([{"date": "2022", "value": 1}, {"date": "2022", "value": 2}], b"[]")


def test_parser_skips_invalid_numeric_values():
    rows = [{"date": "2020", "value": "not-numeric"}, {"date": "2021", "value": "NaN"}]
    assert parse_world_bank_response(rows, b"[]").observations == []


class FakeResponse:
    def __init__(self, payload): self.payload = payload
    def raise_for_status(self): pass
    def json(self): return self.payload


class FakeSession:
    def __init__(self): self.calls = []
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
        def get(self, *args, **kwargs): return FakeResponse({"error": "bad response"})
    with pytest.raises(ValueError, match="Unexpected World Bank response"):
        WorldBankClient(session=BadSession()).fetch_indicator("MWI", "bad")


def test_client_retries_transient_http_error(monkeypatch):
    class RetrySession:
        def __init__(self): self.calls = 0
        def get(self, *args, **kwargs):
            self.calls += 1
            if self.calls == 1: raise requests.ConnectionError("temporary network issue")
            return FakeResponse([{"pages": 1, "lastupdated": "2025-11-30"}, [{"date": "2024", "value": 4}]])
    session = RetrySession()
    monkeypatch.setattr("core.services.world_bank.time.sleep", lambda _: None)
    client = WorldBankClient(session=session)
    rows = client.fetch_indicator("MWI", "FP.CPI.TOTL.ZG")
    assert len(rows) == 1
    assert session.calls == 2
    assert client.provider_updated_at is not None
