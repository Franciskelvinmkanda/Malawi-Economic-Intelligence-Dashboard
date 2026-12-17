# Malawi Economic Intelligence Dashboard

A source-traceable economic data platform for Malawi. The project prioritises verified observations, historical preservation, transparent freshness and reproducible ingestion over unsupported claims of real-time data.

## Project status — 17 December 2026

- Phase 1: Foundation — complete; Supabase PostgreSQL schema provisioned and verified.
- Phase 2: World Bank annual pipeline — implemented and tested; live ingestion currently blocked by upstream World Bank API timeouts and HTTP 502 responses.
- Phase 3: Primary Malawi data — live ingestion verified for RBM daily exchange rates, NSO monthly CPI and NSO monthly merchandise trade.
- Phase 4: Read-only Django API — implemented and CI-verified. React dashboard is still pending.

Current Supabase snapshot: **4 sources, 126 indicators, 126 series and 192 observations**. The observations comprise 114 daily RBM exchange-rate values, 39 monthly NSO CPI values and 39 monthly NSO trade values. Four ingestion runs succeeded; eight failed attempts are retained for audit. There are currently no observation revisions.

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

The World Bank Indicators API remains the international historical comparison source. Its live pipeline has not yet loaded observations because the upstream API has returned repeated timeouts and HTTP 502 responses.

## Architecture

- Backend: Python, Django and Django REST Framework
- Database: Supabase PostgreSQL
- Ingestion: Python HTTP clients and Django management commands
- Validation and tests: pytest and pytest-django
- Frontend: React (planned)
- Automation: GitHub Actions for CI and scheduled/manual ingestion

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATA_POLICY.md](docs/DATA_POLICY.md), [docs/SOURCE_AUDIT.md](docs/SOURCE_AUDIT.md), [docs/API.md](docs/API.md), [docs/ROADMAP.md](docs/ROADMAP.md) and [docs/PHASE_REPORT.md](docs/PHASE_REPORT.md).

## Read-only API

The API is GET-only and exposes only approved sources:

- `GET /api/health/`
- `GET /api/v1/sources/`
- `GET /api/v1/indicators/`
- `GET /api/v1/series/`
- `GET /api/v1/observations/`
- `GET /api/v1/series/{id}/latest/`

Filters, pagination and response fields are documented in [docs/API.md](docs/API.md). The API foundation is implemented but is not a public launch: source permissions, production deployment, rate limiting, monitoring and security review remain outstanding.

## Local development

1. Create a Python virtual environment.
2. Install `requirements.txt`.
3. Copy `.env.example` to `.env` and configure `DJANGO_SECRET_KEY` and `DATABASE_URL`.
4. Run migrations with `python manage.py migrate`.
5. Run tests with `pytest`.
6. Run an ingestion command as required:
   - `python manage.py ingest_rbm_exchange_rates`
   - `python manage.py ingest_nso_cpi`
   - `python manage.py ingest_nso_trade`
   - `python manage.py ingest_world_bank`

GitHub Actions uses repository secrets `MEID_DATABASE_URL` (private Supabase PostgreSQL connection string with SSL) and `MEID_DJANGO_SECRET_KEY`. Never commit or share their values. Workflow artifacts retain raw provider responses for 90 days only; configure durable archive storage and independent backups before production use.

## License

No project-wide open-source license has been selected yet. Do not assume that this repository grants reuse rights until a license is added.
