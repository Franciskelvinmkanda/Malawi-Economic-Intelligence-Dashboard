import hashlib, os
from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from core.models import DataQualityCheck, Indicator, IngestionRun, Observation, ObservationRevision, Series, Source
from core.services.archive import archive_raw_file
from core.services.rbm_exchange_rates import RBMExchangeRatesClient, RBM_URL, parse_rbm_exchange_rates

RATE_TYPES = ("buying", "middle", "selling")

class Command(BaseCommand):
    help = "Ingest the latest officially published daily exchange rates from RBM."
    def add_arguments(self, parser):
        parser.add_argument("--timeout", type=int, default=int(os.getenv("RBM_TIMEOUT_SECONDS", "30")))
    def handle(self, *args, **options):
        source, _ = Source.objects.get_or_create(
            name="Reserve Bank of Malawi Daily Exchange Rates",
            defaults={
                "institution":"Reserve Bank of Malawi", "base_url":RBM_URL,
                "licence":"Review reuse terms before public redistribution",
                "terms_url":"https://www.rbm.mw/", "status":Source.Status.REVIEW,
                "notes":"Primary official daily buying, middle and selling table. Publisher verified; page parser monitoring and reuse review required."
            })
        started = timezone.now()
        run = IngestionRun.objects.create(source=source, started_at=started)
        archive_location = ""
        raw_path = None
        digest = ""
        try:
            html, raw = RBMExchangeRatesClient(timeout=options["timeout"]).fetch_latest()
            digest = hashlib.sha256(raw).hexdigest()
            raw_dir = Path(os.getenv("RAW_DATA_DIR","var/raw")) / "rbm" / "exchange_rates"
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_path = raw_dir / f"{started:%Y%m%dT%H%M%SZ}-{digest[:12]}.html"
            raw_path.write_bytes(raw)
            archive_location = archive_raw_file(raw_path, "rbm/exchange-rates", digest)
            parsed = parse_rbm_exchange_rates(html)
            inserted = revised = 0
            with transaction.atomic():
                for rate in parsed.rates:
                    for rate_type, value in (("buying",rate.buying),("middle",rate.middle),("selling",rate.selling)):
                        code = f"RBM:{rate.currency}:{rate_type.upper()}"
                        indicator, _ = Indicator.objects.get_or_create(code=code, defaults={
                            "name":f"RBM {rate.currency} {rate_type.title()} Exchange Rate",
                            "category":"currency",
                            "description":f"Official RBM {rate_type} rate in Malawi kwacha per one {rate.currency}.",
                            "unit":f"MWK per 1 {rate.currency}", "methodology_url":RBM_URL})
                        series, _ = Series.objects.get_or_create(
                            indicator=indicator, source=source, country_code="MWI",
                            frequency=Series.Frequency.DAILY, seasonal_adjustment="",
                            defaults={"source_series_code":f"{rate.currency}:{rate_type}"})
                        current = Observation.objects.select_for_update().filter(
                            series=series, period_start=parsed.rate_date, period_end=parsed.rate_date).first()
                        if current is None:
                            Observation.objects.create(
                                series=series, period_start=parsed.rate_date, period_end=parsed.rate_date,
                                value=value, source_published_at=None, first_seen_at=started, retrieved_at=started,
                                source_url=RBM_URL, source_status="official_published", raw_payload_hash=digest)
                            inserted += 1
                        else:
                            if current.value != value:
                                ObservationRevision.objects.create(
                                    observation=current, previous_value=current.value, revised_value=value,
                                    detected_at=started, source_published_at=None, raw_payload_hash=digest,
                                    reason="RBM published exchange-rate value changed for the same date")
                                revised += 1
                            current.value, current.retrieved_at = value, started
                            current.source_url, current.source_status = RBM_URL, "official_published"
                            current.raw_payload_hash = digest
                            current.save(update_fields=["value","retrieved_at","source_url","source_status","raw_payload_hash"])
                finished = timezone.now()
                run.status, run.finished_at = IngestionRun.Status.SUCCESS, finished
                run.records_received, run.records_inserted, run.records_revised = len(parsed.rates)*3, inserted, revised
                run.raw_archive_path, run.raw_payload_hash = archive_location, digest
                run.save()
                DataQualityCheck.objects.create(run=run, check_name="rbm_exchange_rate_table_valid",
                    status=DataQualityCheck.Status.PASS,
                    details={"publication_date":parsed.rate_date.isoformat(),"currency_count":len(parsed.rates),
                             "rate_types":list(RATE_TYPES),"source":RBM_URL,"publication_timestamp_not_provided":True},
                    checked_at=finished)
            self.stdout.write(self.style.SUCCESS(
                f"RBM {parsed.rate_date}: {len(parsed.rates)} currencies, {run.records_received} values, "
                f"{inserted} inserted, {revised} revised."))
        except Exception as exc:
            run.status, run.finished_at, run.error_message = IngestionRun.Status.FAILED, timezone.now(), str(exc)[:4000]
            run.raw_archive_path = archive_location or (str(raw_path) if raw_path and raw_path.exists() else "")
            run.raw_payload_hash = digest
            run.save(update_fields=["status","finished_at","error_message","raw_archive_path","raw_payload_hash"])
            raise CommandError(str(exc)) from exc
