from django.db import models
from django.utils import timezone


class Source(models.Model):
    class Status(models.TextChoices):
        APPROVED = "approved", "Approved"
        REVIEW = "review", "Under review"
        REJECTED = "rejected", "Rejected"

    name = models.CharField(max_length=180, unique=True)
    institution = models.CharField(max_length=180)
    base_url = models.URLField()
    licence = models.CharField(max_length=180, blank=True)
    terms_url = models.URLField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.REVIEW)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Indicator(models.Model):
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=80)
    description = models.TextField(blank=True)
    unit = models.CharField(max_length=100, blank=True)
    methodology_url = models.URLField(blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} — {self.name}"


class Series(models.Model):
    class Frequency(models.TextChoices):
        DAILY = "D", "Daily"
        WEEKLY = "W", "Weekly"
        MONTHLY = "M", "Monthly"
        QUARTERLY = "Q", "Quarterly"
        ANNUAL = "A", "Annual"

    indicator = models.ForeignKey(Indicator, on_delete=models.PROTECT, related_name="series")
    source = models.ForeignKey(Source, on_delete=models.PROTECT, related_name="series")
    country_code = models.CharField(max_length=3, default="MWI")
    frequency = models.CharField(max_length=1, choices=Frequency.choices)
    seasonal_adjustment = models.CharField(max_length=40, blank=True)
    source_series_code = models.CharField(max_length=120, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["indicator", "source", "country_code", "frequency", "seasonal_adjustment"],
                name="uniq_meid_series",
            )
        ]

    def __str__(self):
        return f"{self.country_code}:{self.indicator.code}:{self.frequency}"


class Observation(models.Model):
    series = models.ForeignKey(Series, on_delete=models.PROTECT, related_name="observations")
    period_start = models.DateField()
    period_end = models.DateField()
    value = models.DecimalField(max_digits=30, decimal_places=10, null=True, blank=True)
    source_published_at = models.DateTimeField(null=True, blank=True)
    first_seen_at = models.DateTimeField(default=timezone.now)
    retrieved_at = models.DateTimeField()
    source_url = models.URLField()
    source_status = models.CharField(max_length=40, blank=True)
    raw_payload_hash = models.CharField(max_length=64)
    is_derived = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["series", "period_start", "period_end"],
                name="uniq_meid_observation_period",
            )
        ]
        indexes = [
            models.Index(fields=["period_start", "series"], name="core_observ_period_9c1a21_idx"),
            models.Index(fields=["retrieved_at"], name="core_observ_retriev_3dba3a_idx"),
        ]

    def value_as_of(self, timestamp):
        """Return the last known value at a retrieval timestamp using the revision audit trail."""
        if timestamp < self.first_seen_at:
            return None
        value = self.value
        later_revisions = self.revisions.filter(detected_at__gt=timestamp).order_by("-detected_at", "-pk")
        for revision in later_revisions:
            value = revision.previous_value
        return value


class ObservationRevision(models.Model):
    observation = models.ForeignKey(Observation, on_delete=models.PROTECT, related_name="revisions")
    previous_value = models.DecimalField(max_digits=30, decimal_places=10, null=True, blank=True)
    revised_value = models.DecimalField(max_digits=30, decimal_places=10, null=True, blank=True)
    detected_at = models.DateTimeField()
    source_published_at = models.DateTimeField(null=True, blank=True)
    raw_payload_hash = models.CharField(max_length=64)
    reason = models.CharField(max_length=255, default="Provider value changed")


class IngestionRun(models.Model):
    class Status(models.TextChoices):
        RUNNING = "running", "Running"
        SUCCESS = "success", "Success"
        PARTIAL = "partial", "Partial"
        FAILED = "failed", "Failed"

    source = models.ForeignKey(Source, on_delete=models.PROTECT, related_name="ingestion_runs")
    started_at = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)
    records_received = models.PositiveIntegerField(default=0)
    records_inserted = models.PositiveIntegerField(default=0)
    records_revised = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    raw_archive_path = models.TextField(blank=True)
    raw_payload_hash = models.CharField(max_length=64, blank=True)
    provider_updated_at = models.DateTimeField(null=True, blank=True)


class DataQualityCheck(models.Model):
    class Status(models.TextChoices):
        PASS = "pass", "Pass"
        WARNING = "warning", "Warning"
        FAIL = "fail", "Fail"

    run = models.ForeignKey(IngestionRun, on_delete=models.CASCADE, related_name="quality_checks")
    check_name = models.CharField(max_length=120)
    status = models.CharField(max_length=10, choices=Status.choices)
    details = models.JSONField(default=dict, blank=True)
    checked_at = models.DateTimeField()
