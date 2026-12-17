# Roadmap

## Phase 1 — Foundation

- [x] Define source-traceability and frequency-preservation principles.
- [x] Establish Django/PostgreSQL project structure and core entities.
- [x] Add health endpoint and local configuration template.
- [x] Document architecture, data policy and phased delivery.
- [x] Add an initial Django schema migration (runtime verification pending).
- [ ] Configure production PostgreSQL, secrets, backups and durable raw archive.

## Phase 2 — Initial data pipeline

- [x] Implement World Bank Indicators API v2 client with pagination and retry handling.
- [x] Parse annual values without inventing missing observations.
- [x] Archive complete paginated JSON responses and compute SHA-256 hashes.
- [x] Store source, indicator, series, observations and ingestion-run metadata.
- [x] Record changed values in an observation revision table.
- [x] Add automated tests for parser, null handling, duplicate periods, pagination and invalid responses.
- [ ] Run a live integration against the provider and inspect the resulting data in PostgreSQL.
- [ ] Add dataset-specific publication/vintage timestamps and formal plausibility thresholds.

## Phase 3 — Primary Malawi sources

- RBM and NSO source discovery and per-dataset approval.
- Add source-specific importers for accessible APIs, files and official publications.
- Add frequency-aware monthly/quarterly series only where the provider actually publishes them.

## Phase 4 — API and dashboard

- Read-only API endpoints, React interface, historical explorer and download tools.
- Freshness badges, source/methodology panel, missing-data states and regional comparisons.

## Phase 5 — Operations and intelligence

- Scheduled ingestion, monitoring, alerts, backups and data-quality review.
- Derived indicators and forecasts only after sufficient validated history exists.
