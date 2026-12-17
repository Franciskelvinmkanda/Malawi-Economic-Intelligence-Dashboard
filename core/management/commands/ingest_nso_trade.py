import hashlib, os
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from core.services.archive import archive_raw_file
from core.models import (
    DataQualityCheck, Indicator, IngestionRun, Observation,
    ObservationRevision, Series, Source,
)
from core.services.nso_trade import NSOTradeClient, NSO_TRADE_ARCHIVE_URL, parse_nso_trade_report

INDICATORS = (
    ("NSO:TRADE:EXPORTS_USD", "Merchandise exports, US dollars", "exports_usd_millions", "Monthly merchandise exports, valued FOB", "US$ million"),
    ("NSO:TRADE:IMPORTS_USD", "Merchandise imports, US dollars", "imports_usd_millions", "Monthly merchandise imports, valued CIF", "US$ million"),
    ("NSO:TRADE:BALANCE_USD", "Merchandise trade balance, US dollars", "trade_balance_usd_millions", "Monthly exports minus imports; negative values represent a deficit", "US$ million"),
)

class Command(BaseCommand):
    help = "Ingest monthly provisional merchandise trade statistics from official NSO reports."

    def add_arguments(self, parser):
        parser.add_argument("--timeout", type=int, default=int(os.getenv("NSO_TIMEOUT_SECONDS", "30")))

    def handle(self, *args, **options):
        source, _ = Source.objects.get_or_create(
            name="National Statistical Office Malawi International Merchandise Trade Statistics",
            defaults={
                "institution": "National Statistical Office of Malawi",
                "base_url": NSO_TRADE_ARCHIVE_URL,
                "licence": "Review reuse terms before public redistribution",
                "terms_url": "https://nsomalawi.mw/",
                "status": Source.Status.REVIEW,
                "notes": "Primary official monthly merchandise trade reports. Values are provisional; exports FOB and imports CIF. Underlying formal customs records supplied by Malawi Revenue Authority.",
            },
        )
        started = timezone.now()
        run = IngestionRun.objects.create(source=source, started_at=started)
        archive_location = ""
        raw_path = None
        digest = ""
        try:
            report_url, html, raw = NSOTradeClient(timeout=options["timeout"]).fetch_latest_report()
            parsed = parse_nso_trade_report(html)
            digest = hashlib.sha256(raw).hexdigest()
            raw_dir = Path(os.getenv("RAW_DATA_DIR", "var/raw")) / "nso" / "trade"
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_path = raw_dir / f"{started:%Y%m%dT%H%M%SZ}-{digest[:12]}.html"
            raw_path.write_bytes(raw)
            archive_location = archive_raw_file(raw_path, "nso/trade", digest)

            inserted = revised = 0
            with transaction.atomic():
                for code, name, field, description, unit in INDICATORS:
                    indicator, _ = Indicator.objects.get_or_create(code=code, defaults={
                        "name": name, "category": "trade", "description": description,
                        "unit": unit, "methodology_url": report_url,
                    })
                    series, _ = Series.objects.get_or_create(
                        indicator=indicator, source=source, country_code="MWI",
                        frequency=Series.Frequency.MONTHLY, seasonal_adjustment="",
                        defaults={"source_series_code": code},
                    )
                    for item in parsed.observations:
                        value = getattr(item, field)
                        current = Observation.objects.select_for_update().filter(
                            series=series, period_start=item.period_start, period_end=item.period_end,
                        ).first()
                        if current is None:
                            Observation.objects.create(
                                series=series, period_start=item.period_start, period_end=item.period_end,
                                value=value, source_published_at=None, first_seen_at=started,
                                retrieved_at=started, source_url=report_url,
                                source_status="provisional", raw_payload_hash=digest,
                            )
                            inserted += 1
                            continue
                        if current.value != value:
                            ObservationRevision.objects.create(
                                observation=current, previous_value=current.value, revised_value=value,
                                detected_at=started, source_published_at=None, raw_payload_hash=digest,
                                reason="NSO revised a provisional merchandise trade observation",
                            )
                            revised += 1
                        current.value = value
                        current.retrieved_at = started
                        current.source_url = report_url
                        current.source_status = "provisional"
                        current.raw_payload_hash = digest
                        current.save(update_fields=[
                            "value", "retrieved_at", "source_url", "source_status", "raw_payload_hash",
                        ])

                finished = timezone.now()
                run.status = IngestionRun.Status.SUCCESS
                run.finished_at = finished
                run.records_received = len(parsed.observations) * len(INDICATORS)
                run.records_inserted = inserted
                run.records_revised = revised
                run.raw_archive_path = archive_location
                run.raw_payload_hash = digest
                run.save()
                DataQualityCheck.objects.create(
                    run=run,
                    check_name="nso_monthly_trade_report_valid",
                    status=DataQualityCheck.Status.PASS,
                    details={
                        "report_url": report_url,
                        "latest_period": parsed.report_period.isoformat(),
                        "monthly_periods": len(parsed.observations),
                        "indicators": [code for code, *_ in INDICATORS],
                        "provisional": True,
                        "exports_valuation": "FOB",
                        "imports_valuation": "CIF",
                        "currency": "USD",
                    },
                    checked_at=finished,
                )
            self.stdout.write(self.style.SUCCESS(
                f"NSO trade through {parsed.report_period:%Y-%m}: "
                f"{len(parsed.observations)} months, {run.records_received} values, "
                f"{inserted} inserted, {revised} revised."
            ))
        except Exception as exc:
            run.status = IngestionRun.Status.FAILED
            run.finished_at = timezone.now()
            run.error_message = str(exc)[:4000]
            run.raw_archive_path = archive_location or (str(raw_path) if raw_path and raw_path.exists() else "")
            run.raw_payload_hash = digest
            run.save(update_fields=["status", "finished_at", "error_message", "raw_archive_path", "raw_payload_hash"])
            raise CommandError(str(exc)) from exc
