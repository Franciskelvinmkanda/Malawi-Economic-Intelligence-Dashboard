# Roadmap

## Phase 1 — Foundation

- [x] Define source-traceability and frequency-preservation principles.
- [x] Establish Django/PostgreSQL project structure and core entities.
- [x] Add health endpoint and local configuration template.
- [x] Document architecture, data policy and phased delivery.
- [x] Add initial Django schema migrations and verify model/migration consistency in CI.
- [x] Provision the seven operational tables and verify the source database.
- [x] Configure environment-based PostgreSQL connection settings with SSL.
- [x] Create dedicated Neon project and transfer the schema, catalogue, observations and audit history.
- [x] Verify source/target row counts and row-level checksums for all eight tables, foreign-key integrity, constraints, indexes and identity sequences.
- [x] Complete Django runtime and GitHub Actions connection-string cutover to Neon.
- [x] Create a manual Neon snapshot and restore it to a separate branch; verified all seven operational table counts and migration history.
- [ ] Configure an independent off-provider database backup and recurring automated restore tests. The current Neon plan does not enable scheduled snapshot creation.
- [x] Archive ingestion responses as GitHub Actions artifacts for 90 days.
- [ ] Configure a cost-approved durable raw-data archive.

## Phase 2 — Initial data pipeline

- [x] Implement World Bank Indicators API v2 client with pagination, bounded retries and rate-limit handling.
- [x] Parse annual values without filling missing periods or inventing values.
- [x] Archive complete paginated JSON responses and compute SHA-256 hashes.
- [x] Store source, indicator, series, observations and ingestion-run metadata.
- [x] Record changed values in an observation revision table.
- [x] Reconstruct observation values as known at a past retrieval timestamp.
- [x] Track first-seen, provider-updated and retrieval timestamps separately.
- [x] Persist response-quality warnings and rejected-row counts.
- [x] Add parser, HTTP-client, revision and database-backed ingestion-command tests.
- [x] Run GitHub Actions checks for compilation, migration consistency, migrations, tests and Django system checks.
- [x] Successfully ingest all six initial World Bank indicators into the source database.
- [x] Re-run all six World Bank indicators against Neon; all six runs succeeded and returned 396 provider records with zero duplicate inserts or revisions.
- [ ] Confirm dataset-specific publication/vintage timestamps and formal plausibility thresholds for each selected series.

## Phase 3 — Primary Malawi sources

- [x] Audit official RBM, NSO and Ministry of Finance entry points and record unresolved verification work.
- [x] Implement RBM official daily exchange-rate HTML parser and Django ingestion command.
- [x] Preserve RBM buying, middle and selling values as separate daily series with date, retrieval time, source URL and raw SHA-256.
- [x] Add same-date idempotency and revision records.
- [x] Add scheduled weekday RBM ingestion workflow.
- [x] Verify live RBM ingestion: 38 currencies × 3 rate types = 114 daily observations.
- [x] Implement and live-validate NSO monthly headline, food and non-food CPI connector.
- [x] Implement and live-validate NSO monthly merchandise trade connector, preserving provisional status and FOB/CIF valuation basis.
- [x] Re-run RBM, NSO CPI and NSO trade ingestion against Neon. RBM inserted 114 new observations; NSO CPI and trade revalidated their existing 39 records each without duplicates.
- [ ] Review RBM and NSO reuse/redistribution terms before public redistribution.
- [ ] Implement additional official Malawi GDP, agriculture, fiscal and monetary datasets.

## Phase 4 — API and dashboard

- [x] Add versioned read-only Django API for approved sources, indicators, series, observations and latest values.
- [x] Add filters, bounded pagination and source/period/frequency/provenance metadata.
- [x] Enforce public source approval gate; under-review and rejected sources are not exposed.
- [x] Add API tests for approval filtering, provenance, latest values and invalid query parameters.
- [x] Add explicit origin allowlisting for browser API access.
- [x] Verify production API health and all read-only route responses against Neon. Data routes currently return empty collections because every source remains under review.
- [ ] Approve and publish only sources whose dataset-level reuse and redistribution terms have been confirmed.
- [x] Implement the React + TypeScript dashboard based on the approved visual direction, with source-aware empty states and live API integration.
- [ ] Build historical explorer and download tools.
- [ ] Add freshness states, source/methodology panel, missing-data states and regional comparisons.

## Phase 5 — Operations and intelligence

- [ ] Add scheduled ingestion monitoring and failure alerts.
- [ ] Add independent database backups and restoration tests.
- [ ] Add source freshness and data-quality monitoring.
- [ ] Add derived indicators only when calculation methods and input coverage are validated.
- [ ] Add reports, alerts and cross-indicator analysis.
- [ ] Add forecasts only when sufficient validated history exists.

## Phase 6 — Production deployment

- [x] Select Vercel for the Django API and future React frontend.
- [x] Add production proxy/TLS settings and explicit CORS configuration.
- [x] Add a manual Neon readiness and read-only API smoke-check workflow.
- [x] Document Vercel deployment, environment variables and Cloudflare edge configuration.
- [x] Verify Neon through the manual GitHub Actions workflow.
- [x] Configure Vercel production and preview environment variables and deploy the Django API.
- [x] Implement the React frontend in `frontend/` with a separate Vercel project deployment documented.\n- [ ] Create the separate Vercel frontend project, set `VITE_API_BASE_URL`, configure exact API CORS origin and verify production.
- [ ] Connect custom domains through Cloudflare and verify DNS, TLS and edge rules.
- [ ] Add API rate limiting and operational monitoring.
- [ ] Validate public source permissions and approvals.
- [ ] Establish durable raw-data retention and backup policies.
- [ ] Complete performance and recovery testing before public launch.
