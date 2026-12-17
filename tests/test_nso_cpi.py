from datetime import date
from decimal import Decimal
import pytest
import requests

from core.services.nso_cpi import (
    NSOCPIClient, parse_nso_cpi_archive, parse_nso_cpi_report,
)

ARCHIVE = """
<html><a href="/statistical-report/consumer-price-indices-cpi-october-2026/">Consumer Price Indices CPI October 2026</a>
<a href="/statistical-report/consumer-price-indices-cpi-november-2026/">Consumer Price Indices CPI November 2026</a>
<a href="https://example.com/statistical-report/consumer-price-indices-cpi-december-2026/">Fake future report</a></html>
"""

REPORT = """
<html><h1>Consumer Price Indices CPI November 2026</h1>
<table>
<tr><th>Month</th><th>Headline inflation</th><th>Food inflation</th><th>Non-food inflation</th></tr>
<tr><td>Nov 2025</td><td>27.9</td><td>30.1</td><td>24.2</td></tr>
<tr><td>Dec 2025</td><td>26.0</td><td>26.5</td><td>25.2</td></tr>
<tr><td>Jan 2026</td><td>24.9</td><td>22.1</td><td>29.8</td></tr>
<tr><td>Nov 2026</td><td>18.1</td><td>12.9</td><td>27.1</td></tr>
</table></html>
"""

def test_archive_selects_latest_official_cpi_report():
    reports = parse_nso_cpi_archive(ARCHIVE)
    assert reports[0] == (
        date(2026, 11, 1),
        "https://nsomalawi.mw/statistical-report/consumer-price-indices-cpi-november-2026/",
    )
    assert len(reports) == 2

def test_parse_monthly_headline_food_nonfood_history():
    parsed = parse_nso_cpi_report(REPORT)
    assert parsed.report_period == date(2026, 11, 1)
    assert len(parsed.observations) == 4
    latest = parsed.observations[-1]
    assert latest.period_start == date(2026, 11, 1)
    assert latest.period_end == date(2026, 11, 30)
    assert latest.headline_yoy == Decimal("18.1")
    assert latest.food_yoy == Decimal("12.9")
    assert latest.nonfood_yoy == Decimal("27.1")

def test_rejects_empty_report_and_duplicate_months():
    with pytest.raises(ValueError, match="response was empty"):
        parse_nso_cpi_report("")
    duplicate = REPORT.replace("</table>", "<tr><td>Nov 2026</td><td>18.1</td><td>12.9</td><td>27.1</td></tr></table>")
    with pytest.raises(ValueError, match="Duplicate monthly"):
        parse_nso_cpi_report(duplicate)

def test_rejects_invalid_values():
    invalid = REPORT.replace("<td>18.1</td>", "<td>-1</td>")
    with pytest.raises(ValueError, match="Invalid CPI"):
        parse_nso_cpi_report(invalid)

def test_client_fetches_latest_report_from_official_archive(monkeypatch):
    class Response:
        def __init__(self, body):
            self.content = body.encode()
            self.encoding = "utf-8"
        def raise_for_status(self):
            return None
    class Session:
        def __init__(self):
            self.urls = []
        def get(self, url, **kwargs):
            self.urls.append(url)
            return Response(ARCHIVE if "report-type" in url else REPORT)
    session = Session()
    client = NSOCPIClient(session=session)
    url, html, raw = client.fetch_latest_report()
    assert url.endswith("consumer-price-indices-cpi-november-2026/")
    assert len(session.urls) == 2
    assert raw == REPORT.encode()
    assert html == REPORT

@pytest.mark.django_db
def test_command_persists_monthly_cpi_and_records_revisions(monkeypatch, tmp_path):
    from django.core.management import call_command
    from core.models import Indicator, IngestionRun, Observation, ObservationRevision, Series
    responses = [REPORT, REPORT.replace("<td>18.1</td>", "<td>18.2</td>")]
    def fake_fetch(self):
        body = responses.pop(0)
        return (
            "https://nsomalawi.mw/statistical-report/consumer-price-indices-cpi-november-2026/",
            body,
            body.encode(),
        )
    monkeypatch.setattr("core.management.commands.ingest_nso_cpi.NSOCPIClient.fetch_latest_report", fake_fetch)
    monkeypatch.setenv("RAW_DATA_DIR", str(tmp_path))
    call_command("ingest_nso_cpi", verbosity=0)
    series = Series.objects.get(indicator__code="NSO:CPI:HEADLINE_YOY")
    observation = Observation.objects.get(series=series, period_start=date(2026, 11, 1))
    assert series.frequency == Series.Frequency.MONTHLY
    assert observation.period_end == date(2026, 11, 30)
    assert observation.value == Decimal("18.1")
    assert observation.source_published_at is None
    assert observation.raw_payload_hash
    assert IngestionRun.objects.latest("started_at").records_inserted == 12
    call_command("ingest_nso_cpi", verbosity=0)
    observation.refresh_from_db()
    assert observation.value == Decimal("18.2")
    assert ObservationRevision.objects.filter(
        observation=observation, previous_value=Decimal("18.1"), revised_value=Decimal("18.2")
    ).exists()
