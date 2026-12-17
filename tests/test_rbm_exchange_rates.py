from datetime import date
from decimal import Decimal
import pytest, requests
from core.services.rbm_exchange_rates import RBMExchangeRatesClient, parse_rbm_exchange_rates

HTML = """<html><h4>Exchange Rates<span class="date pull-right" id="exhangeRateDate">16-December-2026 </span></h4><table>
<tr><th>Currency</th><th>Buying</th><th>Middle</th><th>Selling</th></tr>
<tr><td>USD</td><td>1717.0236</td><td>1734.0118</td><td>1751.0000</td></tr>
<tr><td>EUR</td><td>1900.1133</td><td>1918.9130</td><td>1937.7126</td></tr></table></html>"""

def test_parse_rbm_official_daily_table():
    parsed = parse_rbm_exchange_rates(HTML)
    assert parsed.rate_date == date(2026,12,16)
    assert parsed.rates[0].currency == "USD"
    assert parsed.rates[0].middle == Decimal("1734.0118")

def test_rejects_missing_date_and_empty_table():
    with pytest.raises(ValueError, match="publication date"):
        parse_rbm_exchange_rates("<h3>Exchange Rates</h3>")
    with pytest.raises(ValueError, match="No currency rate rows"):
        parse_rbm_exchange_rates("<h3>Exchange Rates 16-December-2026</h3><table></table>")

def test_rejects_bad_order_and_duplicate_currency():
    with pytest.raises(ValueError, match="order invalid"):
        parse_rbm_exchange_rates(HTML.replace("1717.0236</td><td>1734.0118","1800</td><td>1734.0118"))
    duplicate = HTML.replace("</table>","<tr><td>USD</td><td>1</td><td>2</td><td>3</td></tr></table>")
    with pytest.raises(ValueError, match="Duplicate currencies"):
        parse_rbm_exchange_rates(duplicate)

def test_client_retries_transient_response(monkeypatch):
    class Response:
        def __init__(self,status,content=b"ok"):
            self.status_code,self.content,self.encoding=status,content,"utf-8"
        def raise_for_status(self):
            if self.status_code >= 400: raise requests.HTTPError(f"HTTP {self.status_code}")
    class Session:
        calls=0
        def get(self,*args,**kwargs):
            self.calls+=1
            return Response(503) if self.calls==1 else Response(200,HTML.encode())
    monkeypatch.setattr("core.services.rbm_exchange_rates.time.sleep",lambda _:None)
    session=Session()
    html,raw=RBMExchangeRatesClient(session=session).fetch_latest()
    assert session.calls==2 and "Exchange Rates" in html and raw==HTML.encode()

@pytest.mark.django_db
def test_command_stores_daily_values_and_revisions(monkeypatch,tmp_path):
    from django.core.management import call_command
    from core.models import Indicator,IngestionRun,Observation,ObservationRevision,Series
    responses=[HTML,HTML.replace("1734.0118","1735.0000")]
    def fake_fetch(self):
        body=responses.pop(0)
        return body,body.encode()
    monkeypatch.setattr("core.management.commands.ingest_rbm_exchange_rates.RBMExchangeRatesClient.fetch_latest",fake_fetch)
    monkeypatch.setenv("RAW_DATA_DIR",str(tmp_path))
    call_command("ingest_rbm_exchange_rates",verbosity=0)
    indicator=Indicator.objects.get(code="RBM:USD:MIDDLE")
    series=Series.objects.get(indicator=indicator)
    observation=Observation.objects.get(series=series)
    assert series.frequency==Series.Frequency.DAILY
    assert observation.period_start==date(2026,12,16)==observation.period_end
    assert observation.value==Decimal("1734.0118")
    assert observation.source_published_at is None and observation.raw_payload_hash
    assert IngestionRun.objects.latest("started_at").records_inserted==6
    call_command("ingest_rbm_exchange_rates",verbosity=0)
    observation.refresh_from_db()
    assert observation.value==Decimal("1735.0000")
    assert ObservationRevision.objects.filter(observation=observation,previous_value=Decimal("1734.0118"),revised_value=Decimal("1735.0000")).exists()
