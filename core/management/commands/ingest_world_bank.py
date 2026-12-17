import hashlib
import os
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone as django_timezone

from core.models import DataQualityCheck, Indicator, IngestionRun, Observation, ObservationRevision, Series, Source
from core.services.archive import archive_raw_file
from core.services.world_bank import WorldBankClient, canonical_json_bytes, parse_world_bank_response

# Observation.value is a DecimalField(max_digits=30, decimal_places=10).
# Normalize provider values to the database precision before comparing them,
# otherwise harmless precision beyond 10 decimal places creates false revisions.
OBSERVATION_QUANTUM = Decimal("0.0000000001")


def normalize_observation_value(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    return value.quantize(OBSERVATION_QUANTUM, rounding=ROUND_HALF_UP)


INDICATORS = [
    ("FP.CPI.TOTL.ZG", "Inflation, consumer prices (annual %)", "prices", "Annual percentage change in consumer prices", "%"),
    ("NY.GDP.MKTP.KD.ZG", "GDP growth (annual %)", "national_accounts", "Annual percentage growth of GDP at market prices based on constant local currency", "%"),
    ("PA.NUS.FCRF", "Official exchange rate (LCU per US$, period average)", "currency", "Annual period-average official exchange rate", "MWK per US$"),
    ("NE.EXP.GNFS.CD", "Exports of goods and services (current US$)", "trade", "Exports of goods and services in current US dollars", "US$"),
    ("NE.IMP.GNFS.CD", "Imports of goods and services (current US$)", "trade", "Imports of goods and services in current US dollars", "US$"),
    ("NV.AGR.TOTL.ZS", "Agriculture, forestry, and fishing, value added (% of GDP)", "agriculture", "Agriculture value added as a percentage of GDP", "% of GDP"),
]


class Command(BaseCommand):
    help = "Ingest Malawi annual indicators from the World Bank Indicators API v2."

    def add_arguments(self, parser):
        parser.add_argument("--indicator", action="append", dest="indicators", help="Indicator code; may be repeated.")
        parser.add_argument("--start-year", type=int, default=1960)
        parser.add_argument("--end-year", type=int, default=datetime.now(timezone.utc).year)

    def handle(self, *args, **options):
        requested = options["indicators"] or []
        selected = [item for item in INDICATORS if not requested or item[0] in requested]
        if requested and len(selected) != len(set(requested)):
            raise CommandError("One or more requested indicator codes are not in the approved initial catalogue.")
        if options["start_year"] > options["end_year"]:
            raise CommandError("--start-year must be less than or equal to --end-year.")

        source, _ = Source.objects.get_or_create(
            name="World Bank Indicators API",
            defaults={
                "institution": "World Bank",
                "base_url": "https://api.worldbank.org/v2",
                "licence": "Verify per dataset",
                "terms_url": "https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets",
                "status": Source.Status.APPROVED,
                "notes": "Cross-country historical macro context; not a substitute for primary Malawi releases.",
            },
        )
        client = WorldBankClient(
            timeout=int(os.getenv("WORLD_BANK_TIMEOUT_SECONDS", "60")),
            per_page=int(os.getenv("WORLD_BANK_PER_PAGE", "1000")),
            max_retries=int(os.getenv("WORLD_BANK_MAX_RETRIES", "5")),
            backoff_seconds=float(os.getenv("WORLD_BANK_BACKOFF_SECONDS", "2")),
            max_backoff_seconds=float(os.getenv("WORLD_BANK_MAX_BACKOFF_SECONDS", "60")),
        )
        failures = []

        for code, name, category, description, unit in selected:
            started = django_timezone.now()
            run = IngestionRun.objects.create(source=source, started_at=started)
            archive_location = ""
            raw_path = None
            digest = ""
            try:
                records = client.fetch_indicator("MWI", code)
                raw_bytes = canonical_json_bytes({"pages": client.response_pages})
                parsed = parse_world_bank_response(records, raw_bytes)

                raw_dir = Path(os.getenv("RAW_DATA_DIR", "var/raw")) / "world_bank" / code
                raw_dir.mkdir(parents=True, exist_ok=True)
                raw_path = raw_dir / f"{started:%Y%m%dT%H%M%SZ}-{parsed.raw_hash[:12]}.json"
                raw_path.write_bytes(raw_bytes)
                digest = parsed.raw_hash
                archive_location = archive_raw_file(raw_path, f"world-bank/{code}", digest)

                indicator, _ = Indicator.objects.get_or_create(
                    code=code,
                    defaults={"name": name, "category": category, "description": description, "unit": unit},
                )
                series, _ = Series.objects.get_or_create(
                    indicator=indicator,
                    source=source,
                    country_code="MWI",
                    frequency=Series.Frequency.ANNUAL,
                    seasonal_adjustment="",
                    defaults={"source_series_code": code},
                )

                inserted = revised = 0
                source_url = (
                    f"https://api.worldbank.org/v2/country/MWI/indicator/{code}"
                    "?format=json&source=2"
                )
                with transaction.atomic():
                    for item in parsed.observations:
                        if item.period_start.year < options["start_year"] or item.period_start.year > options["end_year"]:
                            continue
                        stored_value = normalize_observation_value(item.value)
                        current = Observation.objects.select_for_update().filter(
                            series=series,
                            period_start=item.period_start,
                            period_end=item.period_end,
                        ).first()

                        if current is None:
                            Observation.objects.create(
                                series=series,
                                period_start=item.period_start,
                                period_end=item.period_end,
                                value=stored_value,
                                first_seen_at=started,
                                retrieved_at=started,
                                source_url=source_url,
                                source_status=item.source_status,
                                raw_payload_hash=parsed.raw_hash,
                            )
                            inserted += 1
                            continue

                        if current.value != stored_value:
                            ObservationRevision.objects.create(
                                observation=current,
                                previous_value=current.value,
                                revised_value=stored_value,
                                detected_at=started,
                                source_published_at=None,
                                raw_payload_hash=parsed.raw_hash,
                                reason="World Bank API value changed between retrievals",
                            )
                            revised += 1

                        # Refresh provenance even when the normalized numeric value is unchanged.
                        current.value = stored_value
                        current.retrieved_at = started
                        current.source_url = source_url
                        current.source_status = item.source_status
                        current.raw_payload_hash = parsed.raw_hash
                        current.save(update_fields=[
                            "value", "retrieved_at", "source_url", "source_status", "raw_payload_hash"
                        ])

                    quality_time = django_timezone.now()
                    has_rejections = bool(parsed.rejected_period_rows or parsed.rejected_numeric_rows)
                    no_observations = not parsed.observations
                    run.status = (
                        IngestionRun.Status.PARTIAL
                        if has_rejections or no_observations
                        else IngestionRun.Status.SUCCESS
                    )
                    run.finished_at = quality_time
                    run.records_received = len(records)
                    run.records_inserted = inserted
                    run.records_revised = revised
                    run.raw_archive_path = archive_location
                    run.raw_payload_hash = parsed.raw_hash
                    run.provider_updated_at = client.provider_updated_at
                    run.save()

                    DataQualityCheck.objects.create(
                        run=run,
                        check_name="provider_response_has_observations",
                        status=DataQualityCheck.Status.PASS if parsed.observations else DataQualityCheck.Status.WARNING,
                        details={"parsed_observation_count": len(parsed.observations), "raw_record_count": len(records)},
                        checked_at=quality_time,
                    )
                    if parsed.rejected_period_rows or parsed.rejected_numeric_rows:
                        DataQualityCheck.objects.create(
                            run=run,
                            check_name="provider_rows_rejected",
                            status=DataQualityCheck.Status.WARNING,
                            details={
                                "rejected_period_rows": parsed.rejected_period_rows,
                                "rejected_numeric_rows": parsed.rejected_numeric_rows,
                                "policy": "Rejected rows remain in the archived raw response and are not silently converted.",
                            },
                            checked_at=quality_time,
                        )
                    null_count = sum(1 for observation in parsed.observations if observation.value is None)
                    if null_count:
                        DataQualityCheck.objects.create(
                            run=run,
                            check_name="null_observations_present",
                            status=DataQualityCheck.Status.WARNING,
                            details={"null_count": null_count, "policy": "Retain nulls; never coerce them to zero."},
                            checked_at=quality_time,
                        )

                self.stdout.write(self.style.SUCCESS(
                    f"{code}: raw {len(records)}, parsed {len(parsed.observations)}, "
                    f"inserted {inserted}, revised {revised}, status {run.status}"
                ))
            except Exception as exc:
                # Preserve any pages received before a later page/request failed.
                # Never ingest an incomplete response, but retain it for diagnosis.
                if client.response_pages:
                    partial_bytes = canonical_json_bytes({"pages": client.response_pages, "complete": False})
                    partial_hash = hashlib.sha256(partial_bytes).hexdigest()
                    partial_dir = Path(os.getenv("RAW_DATA_DIR", "var/raw")) / "world_bank" / code
                    partial_dir.mkdir(parents=True, exist_ok=True)
                    partial_path = partial_dir / f"{started:%Y%m%dT%H%M%SZ}-{partial_hash[:12]}-partial.json"
                    partial_path.write_bytes(partial_bytes)
                    try:
                        run.raw_archive_path = archive_raw_file(
                            partial_path, f"world-bank/{code}/partial", partial_hash
                        )
                    except Exception as archive_exc:
                        run.raw_archive_path = str(partial_path)
                        self.stderr.write(self.style.ERROR(
                            f"{code}: partial raw archive verification failed: {archive_exc}"
                        ))
                    run.raw_payload_hash = partial_hash
                    run.provider_updated_at = client.provider_updated_at
                elif archive_location:
                    run.raw_archive_path = archive_location
                    run.raw_payload_hash = digest
                elif raw_path and raw_path.exists():
                    run.raw_archive_path = str(raw_path)
                    run.raw_payload_hash = digest
                run.status = IngestionRun.Status.FAILED
                run.finished_at = django_timezone.now()
                run.error_message = str(exc)[:4000]
                run.save(update_fields=[
                    "status", "finished_at", "error_message", "raw_archive_path",
                    "raw_payload_hash", "provider_updated_at",
                ])
                failures.append(f"{code}: {exc}")
                self.stderr.write(self.style.ERROR(f"{code}: {exc}"))

        if failures:
            raise CommandError("One or more indicators failed: " + "; ".join(failures))
