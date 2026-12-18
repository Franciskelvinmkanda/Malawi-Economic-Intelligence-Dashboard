# Neon database migration and cutover

## Current state — 18 December 2026

A dedicated Neon project has been created for MEID:

- Project: `malawi-economic-intelligence-dashboard`
- Project ID: `crimson-frog-59724862`
- Region: `aws-us-east-2`
- PostgreSQL: 17
- Database: `meid`
- Application role: `meid_app`
- Default branch: `main`

The database schema and application data have been transferred and verified. The Supabase project remains the current live database until the application runtime and GitHub Actions secret are switched and tested.

### Data verification

The following source and target row counts and deterministic row checksums matched:

| Table | Rows |
|---|---:|
| `core_source` | 4 |
| `core_indicator` | 126 |
| `core_series` | 126 |
| `core_ingestionrun` | 31 |
| `core_observation` | 588 |
| `core_observationrevision` | 109 |
| `core_dataqualitycheck` | 27 |
| `django_migrations` | 2 |

The 109 historical revision rows were preserved, including the known historical precision-related false positives. No revision records were removed or rewritten.

The schema was compared against the source database at the column/type/nullability level. Primary keys, unique constraints, check constraints and foreign keys were inspected. Missing non-unique foreign-key indexes were added. Identity sequences were aligned with the imported maximum IDs. The `django_migrations.id` column was aligned to Django's integer type.

Foreign-key integrity checks returned zero orphaned series, observations, revisions, ingestion runs or quality checks.

### Important limitation

The schema was provisioned in Neon to match the existing Django migration state, then the existing `django_migrations` history was transferred. A live Django process has not yet connected to Neon to run `manage.py check`, `showmigrations`, `migrate --check`, the test suite or a real ingestion. Do not mark the cutover complete until those checks pass.

## 1. Connection configuration

Use the Neon connection string for the `meid_app` role. Keep it private and use TLS with `sslmode=require`.

- GitHub Actions repository secret: `MEID_DATABASE_URL`
- GitHub Actions Django secret: `MEID_DJANGO_SECRET_KEY`
- Django runtime environment: `DATABASE_URL`
- Keep `DB_CONN_MAX_AGE=0` for the current pooled/serverless connection configuration.

Never commit the connection string, put it in frontend variables or print it in workflow logs.

The repository's four ingestion workflows already read `MEID_DATABASE_URL`; changing this one secret will direct World Bank, RBM, NSO CPI and NSO trade jobs to Neon. The repository CI workflow intentionally uses SQLite and does not need a production database secret.

## 2. Verify Django against Neon

From a trusted runner with the repository and Neon environment configured, run:

```bash
python manage.py check
python manage.py showmigrations
python manage.py makemigrations --check --dry-run
python manage.py migrate --check
python -m pytest -q --strict-markers
```

The migration state must show the expected `core` migrations as applied. No unexpected migration should be generated.

## 3. Cut over GitHub Actions

1. Replace the repository Actions secret `MEID_DATABASE_URL` with the Neon `meid_app` connection string.
2. Keep `MEID_DJANGO_SECRET_KEY` unchanged.
3. Run the manual World Bank workflow first with its normal indicator set.
4. Confirm the new ingestion run is written to Neon, all six World Bank series remain present and unchanged values produce zero new revisions.
5. Run the RBM, NSO CPI and NSO trade workflows and verify each run and its idempotency.
6. Confirm all scheduled ingestion workflows use the same Neon secret.

Do not run two ingestion systems against different databases during the cutover.

## 4. Cut over the Django application

Identify the actual production Django hosting service and update its server-side `DATABASE_URL` to the Neon connection string. The React frontend must never receive this credential.

After deployment, verify:

- `/api/health/` returns HTTP 200 and reports the database as connected.
- Read-only API endpoints return expected responses.
- Under-review sources remain hidden from public endpoints.
- API observation values, period dates and provenance match the migrated database.
- Application logs contain no database connection errors.

The connected Render workspace did not contain a MEID backend service during the 18 December 2026 check. Confirm the actual Django hosting provider before attempting a deployment environment update.

## 5. Rollback and deletion criteria

Keep Supabase unchanged and available until all of the following are true:

- Django runtime is connected to Neon.
- All automated ingestion workflows are writing to Neon.
- At least one successful live ingestion has been verified on Neon.
- Health and read-only API checks pass against Neon.
- A recoverable backup exists and a restore has been tested.
- No new production writes have gone to Supabase after the cutover.

Only after these conditions are met should the Supabase project be deleted, following a final confirmation and backup check.

## 6. Backups and retention

Neon's project history retention is six hours on the current configuration. This is not an independent backup. Configure a separate database backup/export and test restoration before deleting Supabase.

Raw provider files currently remain on the ingestion runner filesystem and GitHub Actions artifacts expire after 90 days. This is not a permanent raw-data archive. Do not describe Neon as object storage; it is the PostgreSQL database host.
