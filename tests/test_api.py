from datetime import date
from decimal import Decimal
import pytest
from rest_framework.test import APIClient

from core.models import Indicator, Observation, Series, Source


def timezone_now():
    from django.utils import timezone
    return timezone.now()


@pytest.mark.django_db
def test_public_catalogue_exposes_only_approved_sources():
    approved = Source.objects.create(
        name="Approved source", institution="Publisher", base_url="https://example.org",
        status=Source.Status.APPROVED,
    )
    review = Source.objects.create(
        name="Review source", institution="Publisher", base_url="https://review.example.org",
        status=Source.Status.REVIEW,
    )
    approved_indicator = Indicator.objects.create(code="APP:ONE", name="Approved indicator", category="prices", unit="%")
    review_indicator = Indicator.objects.create(code="REV:ONE", name="Review indicator", category="prices", unit="%")
    Series.objects.create(indicator=approved_indicator, source=approved, frequency=Series.Frequency.MONTHLY)
    Series.objects.create(indicator=review_indicator, source=review, frequency=Series.Frequency.MONTHLY)

    client = APIClient()
    sources = client.get("/api/v1/sources/").json()
    indicators = client.get("/api/v1/indicators/").json()
    series = client.get("/api/v1/series/").json()

    assert [item["name"] for item in sources["results"]] == ["Approved source"]
    assert [item["code"] for item in indicators["results"]] == ["APP:ONE"]
    assert [item["indicator_code"] for item in series["results"]] == ["APP:ONE"]


@pytest.mark.django_db
def test_public_observations_include_provenance_and_period_filters():
    source = Source.objects.create(
        name="Approved source", institution="Publisher", base_url="https://example.org",
        status=Source.Status.APPROVED,
    )
    indicator = Indicator.objects.create(code="APP:ONE", name="Approved indicator", category="prices", unit="%")
    series = Series.objects.create(indicator=indicator, source=source, frequency=Series.Frequency.MONTHLY)
    Observation.objects.create(
        series=series, period_start=date(2026, 10, 1), period_end=date(2026, 10, 31),
        value=Decimal("18.6"), retrieved_at=timezone_now(), source_url="https://example.org/report",
        source_status="official_published", raw_payload_hash="a" * 64,
    )
    response = APIClient().get("/api/v1/observations/?start=2026-10-01&end=2026-10-31")
    assert response.status_code == 200
    item = response.json()["results"][0]
    assert item["value"] == "18.6000000000"
    assert item["indicator_code"] == "APP:ONE"
    assert item["source_name"] == "Approved source"
    assert item["source_url"] == "https://example.org/report"
    assert item["source_status"] == "official_published"


@pytest.mark.django_db
def test_invalid_filters_return_validation_error():
    client = APIClient()
    assert client.get("/api/v1/observations/?start=not-a-date").status_code == 400
    assert client.get("/api/v1/series/?frequency=yearly").status_code == 400
    assert client.get("/api/v1/observations/?series=not-numeric").status_code == 400


@pytest.mark.django_db
def test_latest_observation_returns_latest_period():
    source = Source.objects.create(
        name="Approved source", institution="Publisher", base_url="https://example.org",
        status=Source.Status.APPROVED,
    )
    indicator = Indicator.objects.create(code="APP:ONE", name="Approved indicator", category="prices", unit="%")
    series = Series.objects.create(indicator=indicator, source=source, frequency=Series.Frequency.MONTHLY)
    for month, end_day, value in [(9, 30, "19.4"), (10, 31, "18.6")]:
        Observation.objects.create(
            series=series, period_start=date(2026, month, 1),
            period_end=date(2026, month, end_day), value=Decimal(value),
            retrieved_at=timezone_now(), source_url="https://example.org/report",
            raw_payload_hash="b" * 64,
        )
    response = APIClient().get(f"/api/v1/series/{series.id}/latest/")
    assert response.status_code == 200
    assert response.json()["observation"]["value"] == "18.6000000000"


@pytest.mark.django_db
def test_review_source_latest_observation_is_not_public():
    source = Source.objects.create(
        name="Review source", institution="Publisher", base_url="https://example.org",
        status=Source.Status.REVIEW,
    )
    indicator = Indicator.objects.create(code="REV:ONE", name="Review indicator", category="prices")
    series = Series.objects.create(indicator=indicator, source=source, frequency=Series.Frequency.MONTHLY)
    response = APIClient().get(f"/api/v1/series/{series.id}/latest/")
    assert response.status_code == 404


@pytest.mark.django_db
def test_review_data_is_available_only_when_explicitly_requested_and_is_labelled():
    source = Source.objects.create(
        name="Review source", institution="Publisher", base_url="https://review.example.org",
        status=Source.Status.REVIEW,
    )
    indicator = Indicator.objects.create(code="REV:ONE", name="Review indicator", category="prices", unit="%")
    series = Series.objects.create(indicator=indicator, source=source, frequency=Series.Frequency.MONTHLY)
    Observation.objects.create(
        series=series, period_start=date(2026, 10, 1), period_end=date(2026, 10, 31),
        value=Decimal("18.6"), retrieved_at=timezone_now(), source_url="https://review.example.org/report",
        source_status="official_published", raw_payload_hash="c" * 64,
    )
    client = APIClient()
    assert client.get("/api/v1/observations/").json()["count"] == 0
    response = client.get("/api/v1/observations/?include_review=true")
    assert response.status_code == 200
    item = response.json()["results"][0]
    assert item["value"] == "18.6000000000"
    assert item["source_approval_status"] == Source.Status.REVIEW
    assert client.get("/api/v1/sources/?include_review=true").json()["results"][0]["status"] == Source.Status.REVIEW
    assert client.get("/api/v1/indicators/?include_review=true").json()["count"] == 1
    assert client.get("/api/v1/series/?include_review=true").json()["count"] == 1
