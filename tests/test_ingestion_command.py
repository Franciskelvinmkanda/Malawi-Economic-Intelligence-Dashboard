from datetime import datetime, timezone
from decimal import Decimal

import pytest
from django.core.management import call_command

from core.models import DataQualityCheck, IngestionRun, Observation, ObservationRevision


@pytest.mark.django_db
def test_ingestion_records_raw_counts_quality_warnings_and_revisions(monkeypatch, tmp_path):
    payloads = [
        [
            {"date": "2020", "value": "1.25", "obs_status": ""},
            {"date": "2021", "value": None, "obs_status": ""},
            {"date": "invalid", "value": "7"},
        ],
        [
            {"date": "2020", "value": "2.50", "obs_status": ""},
            {"date": "2021", "value": None, "obs_status": ""},
        ],
    ]

    def fake_fetch(self, country_code, indicator_code):
        rows = payloads.pop(0)
        self.response_pages = [[{"pages": 1}, rows]]
        self.provider_updated_at = datetime(2025, 1, 1, tzinfo=timezone.utc)
        return rows

    monkeypatch.setattr(
        "core.management.commands.ingest_world_bank.WorldBankClient.fetch_indicator",
        fake_fetch,
    )
    monkeypatch.setenv("RAW_DATA_DIR", str(tmp_path))

    call_command(
        "ingest_world_bank",
        indicators=["FP.CPI.TOTL.ZG"],
        start_year=2020,
        end_year=2021,
        verbosity=0,
    )
    first_run = IngestionRun.objects.latest("started_at")
    assert first_run.status == IngestionRun.Status.PARTIAL
    assert first_run.records_received == 3
    assert first_run.records_inserted == 2
    assert first_run.records_revised == 0
    assert first_run.raw_archive_path
    assert first_run.raw_payload_hash
    assert first_run.provider_updated_at == datetime(2025, 1, 1, tzinfo=timezone.utc)
    assert first_run.quality_checks.filter(
        check_name="provider_rows_rejected",
        status=DataQualityCheck.Status.WARNING,
    ).exists()
    assert first_run.quality_checks.filter(check_name="null_observations_present").exists()

    original = Observation.objects.get(period_start__year=2020)
    original_retrieved_at = original.retrieved_at
    assert "source=2" in original.source_url
    call_command(
        "ingest_world_bank",
        indicators=["FP.CPI.TOTL.ZG"],
        start_year=2020,
        end_year=2021,
        verbosity=0,
    )

    second_run = IngestionRun.objects.latest("started_at")
    original.refresh_from_db()
    assert second_run.status == IngestionRun.Status.SUCCESS
    assert second_run.records_received == 2
    assert second_run.records_inserted == 0
    assert second_run.records_revised == 1
    assert original.value == Decimal("2.50")
    assert original.retrieved_at >= original_retrieved_at
    assert ObservationRevision.objects.filter(
        observation=original,
        previous_value=Decimal("1.25"),
        revised_value=Decimal("2.50"),
    ).count() == 1
    assert original.value_as_of(original_retrieved_at) == Decimal("1.25")


@pytest.mark.django_db
def test_reingestion_does_not_create_false_revision_for_excess_decimal_precision(monkeypatch, tmp_path):
    rows = [{"date": "2020", "value": "1.23456789012", "obs_status": ""}]

    def fake_fetch(self, country_code, indicator_code):
        self.response_pages = [[{"pages": 1}, rows]]
        self.provider_updated_at = datetime(2025, 1, 1, tzinfo=timezone.utc)
        return rows

    monkeypatch.setattr(
        "core.management.commands.ingest_world_bank.WorldBankClient.fetch_indicator",
        fake_fetch,
    )
    monkeypatch.setenv("RAW_DATA_DIR", str(tmp_path))

    for _ in range(2):
        call_command(
            "ingest_world_bank",
            indicators=["FP.CPI.TOTL.ZG"],
            start_year=2020,
            end_year=2020,
            verbosity=0,
        )

    latest_run = IngestionRun.objects.latest("started_at")
    observation = Observation.objects.get(period_start__year=2020)
    assert observation.value == Decimal("1.2345678901")
    assert latest_run.records_revised == 0
    assert ObservationRevision.objects.filter(observation=observation).count() == 0
