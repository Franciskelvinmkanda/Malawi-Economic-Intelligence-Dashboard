# Malawi Economic Intelligence Dashboard

A source-traceable economic data platform for Malawi. The project prioritises verified observations, historical preservation, transparent freshness and reproducible ingestion over unsupported claims of real-time data.

## Project status — 19 December 2026

- Phase 1: Foundation — complete.
- Phase 2: World Bank annual pipeline — implemented and live-ingested for all six initial indicators.
- Phase 3: Primary Malawi data — live ingestion verified for RBM daily exchange rates, NSO monthly CPI and NSO monthly merchandise trade.
- Phase 4: Read-only Django API and React dashboard interface — implemented; the source registry now approves four scoped datasets, including RBM daily exchange rates for redisplay under permission confirmed by the project owner.
- Database migration: Neon is the live PostgreSQL database for the deployed Django API and scheduled ingestion. Supabase remains available for rollback until independent backup and final recovery checks are complete.
- Deployment: the Django API and React frontend have separate Vercel deployments. Custom domain and Cloudflare edge configuration remain pending.
- Frontend: React + TypeScript dashboard implemented and deployed in `frontend/`; exact CORS origin and production smoke checks remain part of release validation.
- Domain: Cloudflare DNS and edge configuration are pending domain selection.

The Neon database contains 702 observations, 109 historical revision records, 47 ingestion runs and 45 data-quality checks (snapshot: 19 December 2026). Four sources are now approved for their scoped published datasets: World Bank WDI (six individually checked indicators), NSO CPI, aggregate NSO merchandise trade and RBM daily exchange rates (redisplay permission confirmed by the project owner). The public API exposes only approved sources. The API exposes approved sources only; adding `include_review=true` cannot bypass the publication gate. All 109 revision records are no-op false positives from an earlier decimal precision comparison bug; they are retained for audit integrity. See [the data quality audit](docs/DATA_QUALITY_AUDIT_2026-12-19.md) for coverage, null-value, revision and ingestion findings, and [the source reuse review](docs/SOURCE_REUSE_REVIEW_2026-12-19.md) for the evidence, conditions and source-level decisions.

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

NSO trade figures are stored as provisional; exports are FOB and imports CIF. NSO published aggregate statistics are approved for reuse with attribution under the 2023 Malawi Statistical Quality Assurance Framework. NSO trade observations remain provisional. RBM daily exchange rates are approved for redisplay within the scope and conditions of the permission received.

The World Bank Indicators API is approved for the six individually checked WDI indicators under CC BY 4.0. Its six initial series have 66 annual observation rows each; null provider values remain null. New indicators require an individual licence check.

## Architecture

- Backend: Python, Django and Django REST Framework
- Database: PostgreSQL on Neon (live)
- Ingestion: Python HTTP clients and Django management commands
- Validation and tests: pytest and pytest-django
- Frontend: React + TypeScript + Vite (implemented in `frontend/`)
- Automation: GitHub Actions for CI and scheduled/manual ingestion
- Raw source retention: local archive during ingestion plus temporary GitHub Actions artifacts (90 days)

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for the Vercel, Neon and Cloudflare deployment plan. See [docs/NEON_MIGRATION.md](docs/NEON_MIGRATION.md) for the migration verification and cutover checklist. Also see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATA_POLICY.md](docs/DATA_POLICY.md), [docs/SOURCE_AUDIT.md](docs/SOURCE_AUDIT.md), [docs/API.md](docs/API.md), [docs/ROADMAP.md](docs/ROADMAP.md) and [docs/PHASE_REPORT.md](docs/PHASE_REPORT.md).

## Dashboard frontend\n\nThe React dashboard lives in `frontend/`. It uses the public Django read-only API and deliberately displays unavailable states until sources are approved. See [frontend/README.md](frontend/README.md) for local development and separate Vercel deployment instructions.\n\n## Read-only API

The API is GET-only and exposes only approved sources:

- GET /api/health/
- GET /api/v1/sources/
- GET /api/v1/indicators/
- GET /api/v1/series/
- GET /api/v1/observations/
- GET /api/v1/series/{id}/latest/

Filters, pagination and response fields are documented in [docs/API.md](docs/API.md). The API foundation is implemented and has a manual Neon smoke-check workflow. The source reuse decisions are documented, but this is not a public launch: rate limiting, monitoring, security review and final production verification remain outstanding.

## Local development

1. Create a Python virtual environment.
2. Install requirements.txt.
3. Copy .env.example to .env and configure DJANGO_SECRET_KEY and DATABASE_URL.
4. For Neon, use the pooled connection string with sslmode=require and keep the credential private.
5. Set DJANGO_CORS_ALLOWED_ORIGINS to the exact frontend origin when a browser frontend is available.
6. Run migrations with python manage.py migrate.
7. Run tests with pytest.
8. Run an ingestion command as required:
   - python manage.py ingest_rbm_exchange_rates
   - python manage.py ingest_nso_cpi
   - python manage.py ingest_nso_trade
   - python manage.py ingest_world_bank

GitHub Actions uses MEID_DATABASE_URL (a private PostgreSQL connection string) and MEID_DJANGO_SECRET_KEY. Never commit or share their values. Replace MEID_DATABASE_URL only as part of the verified cutover procedure in docs/NEON_MIGRATION.md. Supabase-specific provisioning SQL has been removed from the repository; use Django migrations.

## Data retention and backups

Raw responses are archived locally during each run and attached to GitHub Actions as temporary artifacts for 90 days. This is not permanent raw-data storage. Neon history retention is six hours on the current project configuration and is not an independent backup. Configure database backups and test restoration separately before production launch.

## License

No project-wide open-source license has been selected yet. Do not assume that this repository grants reuse rights until a license is added.
