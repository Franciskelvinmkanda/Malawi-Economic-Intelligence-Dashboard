# Architecture

## System boundaries

- **Django application:** API, source/indicator/series catalogue, persistence and operational records.
- **PostgreSQL:** canonical structured store. SQLite is only a local fallback for lightweight checks and is not the production target.
- **Ingestion service:** provider-specific HTTP clients and parsers, invoked through Django management commands.
- **Raw archive:** immutable JSON response snapshots on disk during development. Production deployment must use durable object storage or a persistent volume and backup policy before relying on it.
- **React client:** planned after the data contract and API are stable.

## Data model

`Source → Series ← Indicator`; a series is identified by indicator, source, country, frequency and seasonal adjustment. Observations carry a real period start/end, nullable value, source URL, retrieval time, source status and raw-payload hash. Revisions record a changed provider value before the current observation is updated. Ingestion runs and quality checks provide operational auditability.

## Time semantics

- `period_start` and `period_end`: period the value describes.
- `source_published_at`: when the provider published the value, if the provider supplies it.
- `retrieved_at`: when this system obtained it.
- `provider_updated_at`: provider-level update time, when available.

These are not interchangeable. The initial World Bank connector imports annual series only. It does not manufacture daily or weekly records from annual values.

## Initial indicators

Inflation, GDP growth, official exchange rate, exports, imports and agriculture value added. All initial World Bank series are annual and are identified by their World Bank indicator codes.

## Deployment boundary

No production database, credentials, scheduled workflow, object storage or frontend deployment is configured by this foundation. Configure secrets outside Git, apply migrations against PostgreSQL, and establish backups and durable raw storage before production use.
