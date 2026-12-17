from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from core.models import Indicator, Observation, ObservationRevision, Series, Source


@pytest.mark.django_db
def test_observation_value_can_be_reconstructed_as_of_a_past_timestamp():
    source = Source.objects.create(
        name="Test source",
        institution="Test institution",
        base_url="https://example.com",
        status=Source.Status.APPROVED,
    )
    indicator = Indicator.objects.create(
        code="TEST.INDICATOR",
        name="Test indicator",
        category="test",
        unit="units",
    )
    series = Series.objects.create(
        indicator=indicator,
        source=source,
        country_code="MWI",
        frequency=Series.Frequency.ANNUAL,
    )
    first_seen = datetime(2024, 1, 1, tzinfo=timezone.utc)
    second_seen = datetime(2025, 1, 1, tzinfo=timezone.utc)
    observation = Observation.objects.create(
        series=series,
        period_start=date(2022, 1, 1),
        period_end=date(2022, 12, 31),
        value=Decimal("3"),
        first_seen_at=datetime(2023, 1, 1, tzinfo=timezone.utc),
        retrieved_at=second_seen + timedelta(days=1),
        source_url="https://example.com/data",
        raw_payload_hash="a" * 64,
    )
    ObservationRevision.objects.create(
        observation=observation,
        previous_value=Decimal("1"),
        revised_value=Decimal("2"),
        detected_at=first_seen,
        raw_payload_hash="b" * 64,
    )
    ObservationRevision.objects.create(
        observation=observation,
        previous_value=Decimal("2"),
        revised_value=Decimal("3"),
        detected_at=second_seen,
        raw_payload_hash="c" * 64,
    )

    assert observation.value_as_of(datetime(2022, 12, 31, tzinfo=timezone.utc)) is None
    assert observation.value_as_of(first_seen - timedelta(seconds=1)) == Decimal("1")
    assert observation.value_as_of(first_seen) == Decimal("2")
    assert observation.value_as_of(second_seen - timedelta(seconds=1)) == Decimal("2")
    assert observation.value_as_of(second_seen) == Decimal("3")
