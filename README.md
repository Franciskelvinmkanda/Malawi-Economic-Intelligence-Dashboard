# Malawi Economic Intelligence Dashboard

A source-traceable economic data platform for Malawi. The project prioritises verified observations, historical preservation, transparent freshness and reproducible ingestion over unsupported claims of real-time data.

## Project status

- Phase 1: Foundation — in progress
- Phase 2: Initial data pipeline — in progress

## Principles

1. Every published value must be traceable to a named source and source URL.
2. Keep the observation period separate from publication and retrieval timestamps.
3. Preserve raw source responses and their SHA-256 hashes.
4. Preserve changed values as revisions; never silently overwrite history.
5. Never convert annual or monthly source values into fabricated daily observations.
6. Label derived aggregations, estimates and provisional values clearly.
7. Treat missing data as unavailable, not zero.

## Initial scope

The first release establishes a source registry, a frequency-aware series model, historical observations and revisions, ingestion run logs, validation checks and a World Bank Indicators API connector for Malawi.

The first connector is an initial historical macroeconomic source, not a substitute for primary Malawi releases from the Reserve Bank of Malawi (RBM), National Statistical Office (NSO) or Ministry of Finance.

## Architecture

- Backend: Python, Django and Django REST Framework
- Database: PostgreSQL
- Ingestion: Python HTTP client and Django management command
- Validation and tests: pytest
- Frontend: React (planned after the data foundation is verified)
- Automation: GitHub Actions (scheduled ingestion to be enabled after deployment configuration)

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/DATA_POLICY.md](docs/DATA_POLICY.md), [docs/ROADMAP.md](docs/ROADMAP.md) and [docs/PHASE_REPORT.md](docs/PHASE_REPORT.md).

## Local development

1. Create a virtual environment.
2. Install `requirements.txt`.
3. Copy `.env.example` to `.env` and configure PostgreSQL.
4. Run migrations with `python manage.py migrate`.
5. Run tests with `pytest`.
6. Run the initial import with `python manage.py ingest_world_bank`.

The connector is designed to be testable with mocked HTTP responses. Live data retrieval requires network access.

## Sources

- World Bank Indicators API: https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api-documentation
- Reserve Bank of Malawi: https://www.rbm.mw/Statistics/EconomicData/Home/
- National Statistical Office of Malawi: https://nsomalawi.mw/
- World Bank Malawi data: https://data.worldbank.org/country/malawi

## License

No project-wide open-source license has been selected yet. Do not assume that this repository grants reuse rights until a license is added.
