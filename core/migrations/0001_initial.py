# Initial schema for the Malawi Economic Intelligence Dashboard.
# Verify this migration against the installed Django version with makemigrations --check.
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name="Source", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(max_length=180, unique=True)), ("institution", models.CharField(max_length=180)),
            ("base_url", models.URLField()), ("licence", models.CharField(blank=True, max_length=180)),
            ("terms_url", models.URLField(blank=True)), ("status", models.CharField(choices=[("approved", "Approved"), ("review", "Under review"), ("rejected", "Rejected")], default="review", max_length=12)),
            ("notes", models.TextField(blank=True)), ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)),
        ]),
        migrations.CreateModel(name="Indicator", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("code", models.CharField(max_length=100, unique=True)), ("name", models.CharField(max_length=255)),
            ("category", models.CharField(max_length=80)), ("description", models.TextField(blank=True)),
            ("unit", models.CharField(blank=True, max_length=100)), ("methodology_url", models.URLField(blank=True)),
            ("active", models.BooleanField(default=True)),
        ]),
        migrations.CreateModel(name="Series", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("country_code", models.CharField(default="MWI", max_length=3)),
            ("frequency", models.CharField(choices=[("D", "Daily"), ("W", "Weekly"), ("M", "Monthly"), ("Q", "Quarterly"), ("A", "Annual")], max_length=1)),
            ("seasonal_adjustment", models.CharField(blank=True, max_length=40)), ("source_series_code", models.CharField(blank=True, max_length=120)),
            ("indicator", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="series", to="core.indicator")),
            ("source", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="series", to="core.source")),
        ]),
        migrations.CreateModel(name="IngestionRun", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("started_at", models.DateTimeField()), ("finished_at", models.DateTimeField(blank=True, null=True)),
            ("status", models.CharField(choices=[("running", "Running"), ("success", "Success"), ("partial", "Partial"), ("failed", "Failed")], default="running", max_length=10)),
            ("records_received", models.PositiveIntegerField(default=0)), ("records_inserted", models.PositiveIntegerField(default=0)),
            ("records_revised", models.PositiveIntegerField(default=0)), ("error_message", models.TextField(blank=True)),
            ("raw_archive_path", models.TextField(blank=True)), ("raw_payload_hash", models.CharField(blank=True, max_length=64)),
            ("provider_updated_at", models.DateTimeField(blank=True, null=True)),
            ("source", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="ingestion_runs", to="core.source")),
        ]),
        migrations.CreateModel(name="Observation", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("period_start", models.DateField()), ("period_end", models.DateField()),
            ("value", models.DecimalField(blank=True, decimal_places=10, max_digits=30, null=True)),
            ("source_published_at", models.DateTimeField(blank=True, null=True)), ("retrieved_at", models.DateTimeField()),
            ("source_url", models.URLField()), ("source_status", models.CharField(blank=True, max_length=40)),
            ("raw_payload_hash", models.CharField(max_length=64)), ("is_derived", models.BooleanField(default=False)),
            ("series", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="observations", to="core.series")),
        ]),
        migrations.CreateModel(name="ObservationRevision", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("previous_value", models.DecimalField(blank=True, decimal_places=10, max_digits=30, null=True)),
            ("revised_value", models.DecimalField(blank=True, decimal_places=10, max_digits=30, null=True)),
            ("detected_at", models.DateTimeField()), ("source_published_at", models.DateTimeField(blank=True, null=True)),
            ("raw_payload_hash", models.CharField(max_length=64)), ("reason", models.CharField(default="Provider value changed", max_length=255)),
            ("observation", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="revisions", to="core.observation")),
        ]),
        migrations.CreateModel(name="DataQualityCheck", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("check_name", models.CharField(max_length=120)), ("status", models.CharField(choices=[("pass", "Pass"), ("warning", "Warning"), ("fail", "Fail")], max_length=10)),
            ("details", models.JSONField(blank=True, default=dict)), ("checked_at", models.DateTimeField()),
            ("run", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="quality_checks", to="core.ingestionrun")),
        ]),
        migrations.AddConstraint(model_name="series", constraint=models.UniqueConstraint(fields=("indicator", "source", "country_code", "frequency", "seasonal_adjustment"), name="uniq_meid_series")),
        migrations.AddConstraint(model_name="observation", constraint=models.UniqueConstraint(fields=("series", "period_start", "period_end"), name="uniq_meid_observation_period")),
        migrations.AddIndex(model_name="observation", index=models.Index(fields=["period_start", "series"], name="core_observ_period_9c1a21_idx")),
        migrations.AddIndex(model_name="observation", index=models.Index(fields=["retrieved_at"], name="core_observ_retriev_3dba3a_idx")),
    ]
