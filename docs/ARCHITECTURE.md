# Architecture

## System boundaries

- **Django application:** API, source/indicator/series catalogue, persistence and operational records.
- **Supabase PostgreSQL:** canonical structured store. Django connects using a private server-side PostgreSQL connection string with SSL.
- **Ingestion service:** provider-specific HTTP clients and parsers, invoked through Django management commands.
- **Raw archive:** immutable provider response snapshots are written locally first. When Cloudflare R2 credentials are configured, Django uploads each file to a private R2 bucket, verifies object size and SHA-256 by reading the object back, and records the durable object URI. Local mode remains available for development; GitHub Actions artifacts are temporary copies, not the permanent archive.
- **React client:** planned after the data contract and API are stable.

## Data model

`Source → Series ← Indicator`; a series is identified by indicator, source, country, frequency and seasonal adjustment. Observations carry a real period start/end, nullable value, first-seen timestamp, latest retrieval time, source URL, source status and raw-payload hash. Revisions preserve each changed value and allow reconstruction of the value known at a past system retrieval timestamp. Ingestion runs and quality checks provide operational auditability.

## Time semantics

- `period_start` and `period_end`: period the value describes.
- `source_published_at`: when the provider published the value, only if supplied.
- `first_seen_at`: when this system first observed the period.
- `retrieved_at`: latest time this system retrieved the observation.
- `provider_updated_at`: provider-level update time, when available.
- Revision `detected_at`: when a changed value was detected by this system.

These timestamps are not interchangeable. The initial World Bank connector imports annual series only. It does not manufacture daily or weekly records from annual values. System-time reconstruction does not imply access to provider publication vintages.

## Initial indicators

Inflation, GDP growth, official exchange rate, exports, imports and agriculture value added. All initial World Bank series are annual and are identified by their World Bank indicator codes.

## Database access and security

The MEID Supabase project contains the seven operational Django tables. Row Level Security is enabled. The operational tables are not granted to the public `anon` or `authenticated` Data API roles and have no public policies. Default privileges for future tables, sequences and functions created by the PostgreSQL owner are also restricted for public client roles. The intended access path is Django using a private server-side database credential; do not expose that credential to React or a browser.

## Deployment boundary

The Supabase schema is provisioned and verified. Production runtime secrets, durable raw archive storage, backup policy, connection-pool configuration, scheduled ingestion, frontend and production monitoring are not configured by this foundation.

## Raw source archive

Raw provider responses are written to the configured local `RAW_DATA_DIR` before parsing. When the optional Cloudflare R2 configuration is present, the ingestion commands upload each raw file to a private R2 bucket using its SHA-256 digest in object metadata, then verify the uploaded object size and digest metadata before recording the `s3://` archive URI. The object key includes the source and immutable timestamp/hash-based filename. If R2 is not configured, local archive paths remain in use and GitHub Actions artifacts provide temporary retention only. R2 object storage is not a substitute for independent PostgreSQL backups.
