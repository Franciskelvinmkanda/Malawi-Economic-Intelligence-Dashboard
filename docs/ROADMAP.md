# Roadmap

## Phase 1 — Foundation

- [x] Define source-traceability and frequency-preservation principles.
- [x] Establish Django/PostgreSQL project structure and core entities.
- [x] Add health endpoint and local configuration template.
- [x] Document architecture, data policy and phased delivery.
- [x] Add initial Django schema migrations and verify model/migration consistency in CI.
- [x] Provision the seven operational tables in MEID Supabase PostgreSQL.
- [x] Enable RLS, revoke Data API access from public client roles and restrict default privileges for future backend-owned objects.
- [x] Configure environment-based PostgreSQL connection settings with SSL.
- [ ] Configure production runtime secrets, durable raw archive, backups and connection pooling.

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
- [ ] Run a live World Bank-to-Supabase ingestion using the deployed Django runtime and durable archive.
- [ ] Confirm dataset-specific publication/vintage timestamps and formal plausibility thresholds for each selected series.

## Phase 3 — Primary Malawi sources

- [x] Audit official RBM, NSO and Ministry of Finance dataset catalogues.
- [x] Record observed frequencies, access methods, priorities and verification gaps in `docs/SOURCE_REGISTRY.md`.
- [x] Document findings and exit criteria in `docs/PHASE3_SOURCE_AUDIT.md`.
- [ ] Inspect and archive representative original files as test fixtures.
- [ ] Review dataset-specific methodology, licensing and reuse terms.
- [ ] Implement and test RBM monthly inflation and exchange-rate importers.
- [ ] Implement NSO CPI and trade importers after canonical files are verified.
- [ ] Implement reviewed Ministry of Finance debt and budget extraction.

## Phase 4 — API and dashboard

- Read-only API endpoints, React interface, historical explorer and download tools.
- Freshness badges, source/methodology panel, missing-data states and regional comparisons.

## Phase 5 — Operations and intelligence

- Scheduled ingestion, monitoring, alerts, backups and data-quality review.
- Derived indicators and forecasts only after sufficient validated history exists.
