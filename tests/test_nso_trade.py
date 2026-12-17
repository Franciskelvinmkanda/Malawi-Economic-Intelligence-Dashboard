from datetime import date
from decimal import Decimal
import pytest

from core.services.nso_trade import (
    NSOTradeClient, parse_nso_trade_archive, parse_nso_trade_report,
)

ARCHIVE = """
<a href="/statistical-report/malawi-international-merchandise-trade-statistics-september-2026/">September 2026 trade</a>
<a href="/statistical-report/malawi-international-merchandise-trade-statistics-october-2026/">October 2026 trade</a>
<a href="https://example.com/statistical-report/malawi-trade-november-2026/">External fake</a>
"""

REPORT = """
<html><p>International Merchandise Trade Statistics (Provisional)</p>
<table>
<tr><th>Month</th><th>Exports</th><th>Imports</th><th>Trade balance</th></tr>
<tr><td>Oct 2025</td><td>88.6</td><td>311.8</td><td>-223.2</td></tr>
<tr><td>Nov 2025</td><td>109.3</td><td>341.6</td><td>-232.3</td></tr>
<tr><td>Sep 2026</td><td>106.1</td><td>337.4</td><td>-231.3</td></tr>
<tr><td>Oct 2026</td><td>149.0</td><td>387.9</td><td>-238.9</td></tr>
</table></html>
"""

def test_archive_selects_latest_official_trade_report():
    reports = parse_nso_trade_archive(ARCHIVE)
    assert reports[0] == (
        date(2026, 10, 1),
        "https://nsomalawi.mw/statistical-report/malawi-international-merchandise-trade-statistics-october-2026/",
    )
    assert len(reports) == 2

def test_parse_monthly_exports_imports_and_balance():
    parsed = parse_nso_trade_report(REPORT)
    assert parsed.report_period == date(2026, 10, 1)
    assert len(parsed.observations) == 4
    latest = parsed.observations[-1]
    assert latest.period_start == date(2026, 10, 1)
    assert latest.period_end == date(2026, 10, 31)
    assert latest.exports_usd_millions == Decimal("149.0")
    assert latest.imports_usd_millions == Decimal("387.9")
    assert latest.trade_balance_usd_millions == Decimal("-238.9")

def test_rejects_non_provisional_report_and_duplicate_months():
    with pytest.raises(ValueError, match="provisional"):
        parse_nso_trade_report(REPORT.replace("(Provisional)", ""))
    duplicate = REPORT.replace("</table>", "<tr><td>Oct 2026</td><td>149.0</td><td>387.9</td><td>-238.9</td></tr></table>")
    with pytest.raises(ValueError, match="Duplicate monthly"):
        parse_nso_trade_report(duplicate)

def test_rejects_unreconciled_trade_values():
    invalid = REPORT.replace("<td>-238.9</td>", "<td>-100</td>")
    with pytest.raises(ValueError, match="unreconciled"):
        parse_nso_trade_report(invalid)

def test_client_discovers_and_fetches_latest_report():
    class Response:
        def __init__(self, body):
            self.content, self.encoding = body.encode(), "utf-8"
        def raise_for_status(self):
            return None
    class Session:
        def __init__(self): self.urls = []
        def get(self, url, **kwargs):
            self.urls.append(url)
            return Response(ARCHIVE if "report-type" in url else REPORT)
    session = Session()
    url, html, raw = NSOTradeClient(session=session).fetch_latest_report()
    assert url.endswith("october-2026/")
    assert len(session.urls) == 2
    assert html == REPORT and raw == REPORT.encode()

@pytest.mark.django_db
def test_command_persists_provisional_trade_series_and_revisions(monkeypatch, tmp_path):
    from django.core.management import call_command
    from core.models import Indicator, IngestionRun, Observation, ObservationRevision, Series
    responses = [REPORT, REPORT.replace("<td>149.0</td>", "<td>150.0</td>").replace("<td>-238.9</td>", "<td>-237.9</td>")]
    def fake_fetch(self):
        body = responses.pop(0)
        return (
            "https://nsomalawi.mw/statistical-report/malawi-international-merchandise-trade-statistics-october-2026/",
            body,
            body.encode(),
        )
    monkeypatch.setattr("core.management.commands.ingest_nso_trade.NSOTradeClient.fetch_latest_report", fake_fetch)
    monkeypatch.setenv("RAW_DATA_DIR", str(tmp_path))
    call_command("ingest_nso_trade", verbosity=0)
    series = Series.objects.get(indicator__code="NSO:TRADE:EXPORTS_USD")
    observation = Observation.objects.get(series=series, period_start=date(2026, 10, 1))
    assert series.frequency == Series.Frequency.MONTHLY
    assert observation.period_end == date(2026, 10, 31)
    assert observation.value == Decimal("149.0")
    assert observation.source_status == "provisional"
    assert observation.source_published_at is None
    assert IngestionRun.objects.latest("started_at").records_inserted == 12
    call_command("ingest_nso_trade", verbosity=0)
    observation.refresh_from_db()
    assert observation.value == Decimal("150.0")
    assert ObservationRevision.objects.filter(
        observation=observation, previous_value=Decimal("149.0"), revised_value=Decimal("150.0")
    ).exists()
