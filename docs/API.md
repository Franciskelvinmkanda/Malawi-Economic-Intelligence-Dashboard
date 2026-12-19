# MEID read-only API

Base path: `/api/v1/`

All endpoints are GET-only. Public endpoints return records only when their source registry status is `approved`. Sources under review or rejected are excluded from source, indicator, series, observation and latest-value endpoints. The `include_review` query parameter does not override this rule and is ignored. This is a publication gate, not a substitute for legal review: do not approve a source for public redistribution until its dataset terms are checked.

## Endpoints

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/sources/` | Approved sources |
| `GET /api/v1/indicators/` | Indicators with at least one approved series |
| `GET /api/v1/series/` | Approved series |
| `GET /api/v1/observations/` | Approved observations |
| `GET /api/v1/series/{id}/latest/` | Latest observation for an approved series |
| `GET /api/health/` | API and database health |

## Query parameters

- `page`: page number.
- `page_size`: 1–500; default 100.
- `indicator`: exact indicator code on the series endpoint.
- `frequency`: `D`, `W`, `M`, `Q` or `A`.
- `series`: numeric series ID on observations.
- `start` / `end`: inclusive date bounds in `YYYY-MM-DD` format.

Observation responses include indicator code/name, unit, source, source URL, observation period, source status, retrieval timestamp, publication timestamp when supplied, raw response hash and derived flag. The API does not transform or interpolate observations.

## Publication status

RBM and NSO sources currently remain under review for reuse/redistribution terms, so their records are intentionally excluded from these public endpoints. The API is implemented and tested but should not be advertised as a public data service until source approvals, production deployment, rate limiting, monitoring and security review are complete.
