# Roadmap

## Phase 1 — Foundation

- [x] Define source-traceability and frequency-preservation principles.
- [x] Establish Django/PostgreSQL project structure and core entities.
- [x] Add health endpoint and local configuration template.
- [x] Document architecture, data policy and phased delivery.
- [x] Add initial Django schema migrations and verify model/migration consistency in CI.
- [x] Provision the seven operational tables in the existing Supabase-hosted PostgreSQL database.
- [x] Enable RLS, revoke Data API access from public client roles and restrict default privileges for future backend-owned objects.
- [x] Configure environment-based PostgreSQL connection settings with SSL.
- [ ] Provision Neon, migrate the existing schema and data, verify counts/constraints, then switch the production connection string.
- [ ] Configure independent database backups and a cost-approved durable raw-data archive.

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
- [ ] Run a live World Bank-to-PostgreSQL ingestion using the deployed Django runtime.
- [ ] Confirm dataset-specific publication/vintage timestamps and formal plausibility thresholds for each selected series.

## Phase 3 — Primary Malawi sources

- [x] Audit official RBM, NSO and Ministry of Finance entry points and record unresolved verification work.
- [x] Implement RBM official daily exchange-rate HTML parser and Django ingestion command.
- [x] Preserve RBM buying, middle and selling values as separate daily series with date, retrieval time, source URL and raw SHA-256.
- [x] Add same-date idempotency and revision records.
- [x] Add scheduled weekday RBM ingestion workflow.
- [x] Pass CI: 18 tests passed, compilation, migration consistency, SQLite migrations and Django system checks all passed.
- [x] Verify live RBM-to-PostgreSQL ingestion: 38 currencies, 114 daily observations (buying, middle and selling), publication date 17 December 2026.
- [ ] Review RBM reuse/redistribution terms before public redistribution.
- [x] Implement and live-validate NSO monthly headline, food and non-food year-on-year CPI connector (PR #7; 39 observations loaded).
- [ ] Implement RBM monthly financial/inflation datasets and NSO trade/GDP/agriculture connectors.
- [ ] Review RBM and NSO reuse/redistribution terms before public redistribution.

## Phase 4 — API and dashboard

- [x] Add versioned read-only Django API for approved sources, indicators, series, observations and latest values.
- [x] Add filters, bounded pagination and source/period/frequency/provenance metadata.
- [x] Enforce public source approval gate; under-review and rejected sources are not exposed.
- [x] Add API tests for approval filtering, provenance, latest values and invalid query parameters.
- [ ] Build React interface, historical explorer and download tools.
- [ ] Add freshness badges, source/methodology panel, missing-data states and regional comparisons.

## Phase 5 — Operations and intelligence

- Scheduled ingestion, monitoring, alerts, backups and data-quality review.
- Derived indicators and forecasts only after sufficient validated history exists.


## Phase 3 — Next verified dataset

- [x] Implement and live-verify NSO monthly international merchandise trade statistics (exports, imports and trade balance), preserving provisional status and USD units.


## Database hosting transition

- [ ] Create a Neon project and use its pooled PostgreSQL connection string with TLS.
- [ ] Migrate the existing PostgreSQL schema, catalogue, observations, revision history and ingestion audit records to Neon.
- [ ] Verify table counts, latest periods, constraints and Django migration state before cutover.
- [ ] Update MEID_DATABASE_URL only after the Neon migration is verified.
