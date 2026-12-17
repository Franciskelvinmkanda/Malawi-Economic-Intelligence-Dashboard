# Architecture

## System boundaries

- **Django application:** API, source/indicator/series catalogue, persistence and operational records.
- **PostgreSQL:** canonical structured store. Neon is the selected hosting target. Django connects using a private PostgreSQL connection string with TLS; use Neon’s pooled connection endpoint for automated jobs and deployed runtimes.
- **Ingestion service:** provider-specific HTTP clients and parsers, invoked through Django management commands.
- **Raw archive:** immutable provider response snapshots are written locally under RAW_DATA_DIR. GitHub Actions uploads temporary run artifacts with a 90-day retention period. No paid object-storage service is configured; production must add a cost-approved durable archive and independent database backups before relying on long-term retention.
- **React client:** planned after the data contract and API are stable.

## Data model

Source → Series ← Indicator; a series is identified by indicator, source, country, frequency and seasonal adjustment. Observations carry a real period start/end, nullable value, first-seen timestamp, latest retrieval time, source URL, source status and raw-payload hash. Revisions preserve each changed value and allow reconstruction of the value known at a past system retrieval timestamp. Ingestion runs and quality checks provide operational auditability.

## Time semantics

- period_start and period_end: period the value describes.
- source_published_at: when the provider published the value, only if supplied.
- first_seen_at: when this system first observed the period.
- retrieved_at: latest time this system retrieved the observation.
- provider_updated_at: provider-level update time, when available.
- Revision detected_at: when a changed value was detected by this system.

These timestamps are not interchangeable. The initial World Bank connector imports annual series only. It does not manufacture daily or weekly records from annual values. System-time reconstruction does not imply access to provider publication vintages.

## Initial indicators

Inflation, GDP growth, official exchange rate, exports, imports and agriculture value added. All initial World Bank series are annual and are identified by their World Bank indicator codes.

## Database access and security

The application uses standard PostgreSQL through Django’s DATABASE_URL setting and is not coupled to a vendor-specific SDK or Data API. For Neon, store the private pooled connection string in the GitHub Actions secret MEID_DATABASE_URL and the deployed backend environment. Keep sslmode=require, do not expose credentials to React or a browser, and use a least-privilege database role for the application. Django migrations are the schema source of truth. Supabase-specific provisioning SQL has been removed from the repository.

The currently verified live database is still the existing Supabase PostgreSQL project. Neon becomes the active database only after a Neon project is provisioned, the schema and data are migrated, row counts and key constraints are verified, and MEID_DATABASE_URL is updated. Do not switch scheduled ingestion to an empty Neon database.

## Deployment boundary

The Django schema and provider-neutral PostgreSQL configuration are implemented. The Neon project provisioning, production secret cutover, durable raw archive, independent backups, connection-pool configuration, frontend and production monitoring remain operational tasks.

## Raw source archive

Raw provider responses are written to the configured local RAW_DATA_DIR before parsing. The archive helper verifies the local file against its SHA-256 digest and records the local path. GitHub Actions artifacts are temporary copies with 90-day retention, not a durable archive and not a substitute for independent PostgreSQL backups.
