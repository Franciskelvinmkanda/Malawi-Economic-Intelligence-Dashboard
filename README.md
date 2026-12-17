# Malawi Economic Intelligence Dashboard

A source-traceable economic data platform for Malawi. The project prioritises verified observations, historical preservation, transparent freshness and reproducible ingestion over unsupported claims of real-time data.

## Project status — 17 December 2026

- Phase 1: Foundation — complete; PostgreSQL schema provisioned and verified in the existing Supabase-hosted database.
- Phase 2: World Bank annual pipeline — implemented and tested; all six indicators have been ingested successfully.
- Phase 3: Primary Malawi data — live ingestion verified for RBM daily exchange rates, NSO monthly CPI and NSO monthly merchandise trade.
- Phase 4: Read-only Django API — implemented and CI-verified. React dashboard is still pending.
- Database direction: Neon is the selected PostgreSQL host. The current live database remains Supabase until a verified migration and connection-string cutover are completed.

Current verified database snapshot before migration: 588 observations, 109 historical revision records and 15 successful ingestion runs. The 109 revision records include known historical false positives from an earlier decimal precision comparison bug; they are retained for audit integrity.

## Principles

1. Every published value must be traceable to a named source and source URL.
2. Keep the observation period separate from publication, first-seen and retrieval timestamps.
3. Preserve raw source responses and their SHA-256 hashes.
4. Preserve changed values as revisions and support reconstruction of values as known at a past retrieval timestamp.
5. Never convert annual or monthly source values into fabricated daily observations.
6. Label derived aggregations, estimates and provisional values clearly.
7. Treat missing data as unavailable, not zero.
8. Keep the ingestion database connection private; public API access is filtered by the source registry approval status.

## Verified primary sources

- **Reserve Bank of Malawi:** daily official buying, middle and selling exchange rates. Official source page: https://www.rbm.mw/Statistics/MajorRates/Home/
- **National Statistical Office:** monthly headline, food and non-food year-on-year CPI. Official report archive: https://nsomalawi.mw/report-type/consumer-price-index/
- **National Statistical Office:** monthly merchandise exports, imports and trade balance. Official report archive: https://nsomalawi.mw/report-type/trade-balance/

NSO trade figures are stored as provisional; exports are FOB and imports CIF. RBM and NSO source records remain under review for reuse/redistribution terms. Their observations are therefore intentionally excluded from the public API until those terms are reviewed and the sources are approved.

The World Bank Indicators API is the international historical comparison source. Its six initial WDI series have 66 annual observation rows each; null provider values remain null.

## Architecture

- Backend: Python, Django and Django REST Framework
- Database: PostgreSQL (Neon selected; migration from the existing Supabase-hosted database pending)
- Ingestion: Python HTTP clients and Django management commands
- Validation and tests: pytest and pytest-django
- Frontend: React (planned)
- Automation: GitHub Actions for CI and scheduled/manual ingestion
- Raw source retention: local archive during ingestion plus temporary GitHub Actions artifacts (90 days)

See [docs/NEON_MIGRATION.md](docs/NEON_MIGRATION.md) for the safe database transition procedure. Also see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATA_POLICY.md](docs/DATA_POLICY.md), [docs/SOURCE_AUDIT.md](docs/SOURCE_AUDIT.md), [docs/API.md](docs/API.md), [docs/ROADMAP.md](docs/ROADMAP.md) and [docs/PHASE_REPORT.md](docs/PHASE_REPORT.md).

## Read-only API

The API is GET-only and exposes only approved sources:

- GET /api/health/
- GET /api/v1/sources/
- GET /api/v1/indicators/
- GET /api/v1/series/
- GET /api/v1/observations/
- GET /api/v1/series/{id}/latest/

Filters, pagination and response fields are documented in [docs/API.md](docs/API.md). The API foundation is implemented but is not a public launch: source permissions, production deployment, rate limiting, monitoring and security review remain outstanding.

## Local development

1. Create a Python virtual environment.
2. Install requirements.txt.
3. Copy .env.example to .env and configure DJANGO_SECRET_KEY and DATABASE_URL.
4. For Neon, use the pooled connection string with sslmode=require and keep the credential private.
5. Run migrations with python manage.py migrate.
6. Run tests with pytest.
7. Run an ingestion command as required:
   - python manage.py ingest_rbm_exchange_rates
   - python manage.py ingest_nso_cpi
   - python manage.py ingest_nso_trade
   - python manage.py ingest_world_bank

GitHub Actions uses MEID_DATABASE_URL (a private PostgreSQL connection string) and MEID_DJANGO_SECRET_KEY. Never commit or share their values. Before replacing the existing database secret with Neon, migrate the existing database and verify the data. Supabase-specific provisioning SQL has been removed from the repository; use Django migrations.

## Data retention and backups

Raw responses are archived locally during each run and attached to GitHub Actions as temporary artifacts for 90 days. This is not permanent raw-data storage. Choose a no-cost or approved durable archive before production. Database backups must be configured and restoration tested separately.

## License

No project-wide open-source license has been selected yet. Do not assume that this repository grants reuse rights until a license is added.
