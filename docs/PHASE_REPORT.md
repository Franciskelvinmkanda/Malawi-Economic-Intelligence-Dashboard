# Phase completion report

## Phase 1 — Foundation

**Implementation complete; the existing PostgreSQL host schema provisioned and verified.**

Implemented:
- Django project structure and environment-based PostgreSQL configuration with SSL.
- Source, indicator, series, observation, observation revision, ingestion run and data-quality models.
- Initial schema migrations, including first-seen timestamp support.
- Health endpoint and environment template.
- Architecture, data policy, roadmap and project documentation.
- Seven operational tables provisioned in the MEID the existing PostgreSQL host project.
- RLS enabled on operational tables; public `anon` and `authenticated` roles have no table grants or policies. Default privileges for future owner-created tables, sequences and functions are also restricted. Django is expected to connect through a private server-side database credential.

Verification:
- The latest GitHub Actions run at `aec35090846297c2d73933a38b48f2d6d8b30452` passed: Python compilation, `makemigrations --check --dry-run`, SQLite migration application, **13 tests passed**, and Django system checks reported no issues.
- the existing PostgreSQL host table inspection confirmed all seven operational tables, expected columns, primary keys and foreign-key relationships.
- The initial World Bank catalogue is seeded in the existing PostgreSQL host: one source, six indicators and six annual series. The source remains under review pending dataset-specific methodology and reuse-term checks.
- Five versioned the existing PostgreSQL host SQL migrations are tracked in the repository and applied to the project, covering the initial schema, first-seen timestamp, catalogue seed, event-function access and restrictive default privileges.
- Security advisors no longer report publicly executable security-definer functions. The eight RLS-without-policy informational findings are expected for the private backend-only operational tables; public client roles have no table grants.

Outstanding operational work:
- Configure the deployed Django runtime and private `DATABASE_URL` secret.
- Configure durable raw-response storage and backups before production operation.
- Configure production connection pooling based on the Django runtime and the existing PostgreSQL host connection type.

## Phase 2 — Initial data pipeline

**Implementation complete for the initial World Bank annual connector; CI passes. A live World Bank-to-the existing PostgreSQL host observation load remains blocked by upstream API timeouts and HTTP 502 responses.**

Implemented:
- World Bank Indicators API v2 client with pagination, bounded retries, rate-limit handling and UTC-normalised provider update timestamps.
- Annual-only parser that preserves null values and reports invalid rows rather than silently dropping them.
- Complete paginated raw JSON archive and SHA-256 provenance hash.
- Six initial annual indicators: inflation, GDP growth, official exchange rate, exports, imports and agriculture value added.
- Transactional observation persistence, revision recording and ingestion-run status tracking.
- Separate first-seen, retrieved and provider-updated timestamps.
- Historical value reconstruction from recorded revisions.
- Data-quality warnings for empty responses, null observations and rejected rows.
- Tests for parsing, pagination, retries, rate limits, revisions, historical reconstruction and database-backed ingestion command behaviour.

Verification:
- Latest verified CI for the RBM connector and full suite: **18 tests passed**, compilation, migration consistency, SQLite migrations and Django system checks succeeded.
- The live World Bank workflow successfully connected to the existing PostgreSQL host and applied migrations, but the upstream World Bank API returned repeated read timeouts and HTTP 502 responses. Six failed World Bank ingestion-run records were retained; no World Bank observations were inserted.
- Repository Actions secrets `MEID_DATABASE_URL` and `MEID_DJANGO_SECRET_KEY` are configured. The World Bank workflow is available for manual ingestion and its raw artifact retention is 90 days, not a durable archive.

## Important limits

- The initial connector is annual and uses international World Bank data; it is not a real-time feed.
- Source-level `lastupdated` is not a dataset-specific publication date. Publication/vintage metadata must only be displayed when the provider supplies it.
- Full as-of reconstruction is based on the system's first-seen and detected revision timestamps; it does not claim to reconstruct provider publication vintages that the provider never exposes.
- Raw archives currently write to the configured runtime filesystem. Production must use durable storage with retention and backup controls.
- No React frontend, public read-only API, user authentication, production deployment, scheduled ingestion or production monitoring is part of these two phases.


## Phase 3 — RBM daily exchange rates

**Code merged to main; automated CI passed; live RBM-to-the existing PostgreSQL host ingestion verified.**

- Official publisher selected: RBM Major Rates page. IMF metadata independently confirms daily RBM publication.
- Added a parser for the dated HTML table and a Django command that stores buying, middle and selling as separate daily series.
- Added raw HTML SHA-256 archiving, same-date revision handling, quality checks and a weekday scheduled workflow.
- The page does not expose a publication timestamp in the inspected data; the connector leaves `source_published_at` null.
- Source remains under review for reuse/redistribution terms. The publisher identity is verified, but a formal machine API contract has not been established.
- New tests cover parsing, invalid tables, duplicate currencies, retry behaviour, persistence, idempotency and revisions.
- PR #3 merged as commit `e7ee54efb4431fd11a4f2579befb8a5e549f019f`.
- GitHub Actions CI passed: **18 tests passed**, Python compilation, migration consistency, SQLite migrations and Django system checks all succeeded.
- PR #4 added a narrow main-branch push trigger for RBM connector/workflow changes and was merged as `181fe466616d778daa36e15c4e53af3d699fab60`.
- Live RBM-to-the existing PostgreSQL host ingestion succeeded on 17 December 2026: 38 currencies × 3 rate types = **114 observations** and 114 daily series, all for the RBM publication date 17 December 2026.
- the existing PostgreSQL host verification confirmed one successful RBM run, 114 inserted observations, zero revisions on the first load and one passing data-quality check.
- USD values stored: buying MWK 1,717.0236; middle MWK 1,734.0118; selling MWK 1,751.0000. EUR middle: MWK 1,906.9465.
- The raw HTML artifact was uploaded to GitHub Actions artifact storage with a 90-day expiry (17 March 2027). This is verified run evidence, not the long-term raw archive solution.
- Two earlier RBM attempts failed before data persistence because the parser initially expected the date in a heading. The archived live HTML revealed the date span, the parser was corrected, CI passed again, and the final run succeeded.

## Current the existing PostgreSQL host data snapshot — 17 December 2026

- 2 registered sources; 120 indicators; 120 series.
- 114 observations, all from the RBM daily exchange-rate publication dated 17 December 2026.
- 0 observation revisions on the first successful RBM load.
- 1 successful ingestion run and 8 failed attempts retained for audit (6 World Bank upstream failures and 2 early RBM parser failures).
- 1 passing RBM data-quality check and 0 warnings.
- World Bank source has no observations yet. RBM reuse/redistribution terms, durable raw-data retention, independent backups, production connection pooling, and NSO/Ministry connectors remain outstanding.


## Phase 3 — NSO monthly CPI connector

**Implemented, merged and live-verified.**

- PR #7 merged as `077d0a433f4a556891a0d364c1e581949461fba0`; PR #8 merged as `e88db5db88ee2492238f872dc6f0f3939288260a`.
- Official NSO CPI archive and November 2026 report verified. Connector discovers the latest dated official report and parses the monthly headline, food and non-food year-on-year inflation history.
- Added monthly series, idempotent persistence, revision history, provenance, raw HTML SHA-256 archive, quality check, bounded HTTP retries, tests and a twice-monthly workflow.
- Two live NSO-to-the existing PostgreSQL host runs succeeded. First run inserted **39 observations** (13 months × 3 series); second run inserted **0** and revised **0**, confirming idempotency.
- the existing PostgreSQL host confirms periods from November 2025 through November 2026, with latest values: headline 18.1%, food 12.9%, non-food 27.1%.
- The first live data-quality check passed. The source publication timestamp is not inferred; raw HTML is temporarily retained as a 90-day GitHub Actions artifact.
- Source remains under review pending reuse/redistribution terms.

## Phase 3 — Current the existing PostgreSQL host snapshot — 17 December 2026

- 3 sources; 123 indicators; 123 series; 153 observations; 0 revisions.
- 3 successful ingestion runs: 1 RBM daily exchange-rate run and 2 NSO CPI runs.
- 8 failed attempts retained for audit: 6 World Bank upstream API failures and 2 early RBM parser failures.
- The 153 observations comprise 114 daily RBM exchange-rate values and 39 monthly NSO CPI values.
- World Bank source still has no observations. Durable raw archive, independent backups, production connection pooling, reuse-term reviews and additional NSO/Ministry connectors remain outstanding.


## Phase 3 — NSO monthly merchandise trade connector

**Implemented, merged and live-verified.**

- PR #9 merged as `c56d8af2058f310fa4d665952b74a9b22633a73f`.
- Connector discovers the latest dated official NSO trade report and parses monthly exports, imports and trade balance in US$ millions.
- Preserves provisional status, FOB export valuation and CIF import valuation; validates exports minus imports against the published balance within rounding tolerance.
- Added revision handling, provenance, raw HTML SHA-256 archive, data-quality check, parser/client/command tests and twice-monthly scheduled workflow.
- Live NSO-to-the existing PostgreSQL host run succeeded: 13 months × 3 series = **39 observations** inserted, 0 revised.
- the existing PostgreSQL host confirms October 2026 values: exports US$149.0m, imports US$387.9m, trade balance -US$238.9m. The observation status is `provisional` and the quality check passed.
- The source publication timestamp is not inferred; raw HTML is temporarily retained as a 90-day GitHub Actions artifact. Reuse/redistribution terms remain under review.

## Current the existing PostgreSQL host data snapshot — 17 December 2026

- 4 sources; 126 indicators; 126 series; 192 observations; 0 revisions.
- 4 successful ingestion runs: RBM daily exchange rates (114 observations), NSO monthly CPI (39 observations), NSO monthly trade (39 observations), plus one additional NSO CPI idempotency run.
- 8 failed attempts retained for audit: 6 World Bank upstream API failures and 2 early RBM parser failures.
- 192 observations comprise 114 daily RBM rate values, 39 monthly CPI values and 39 monthly trade values.
- World Bank source still has no observations. Durable raw archive, independent backups, production connection pooling, reuse-term reviews, and NSO/Ministry GDP/agriculture/fiscal connectors remain outstanding.


## Phase 4 — Read-only Django API foundation

**Implemented, merged and CI-verified.**

- PR #10 merged as `cb92e79b618f2d7be3aba0b8ab5df21c55caa01d`.
- Added GET-only endpoints for approved sources, indicators, series, observations and latest observation by series.
- Added date, series, indicator and frequency filters, bounded pagination and full source/period/retrieval provenance in observation responses.
- Public endpoints expose only sources whose registry status is `approved`; RBM and NSO sources under reuse review remain hidden. No the existing PostgreSQL host Data API grants were added; Django remains the only API layer.
- Added API documentation and tests for publication gating, filters, latest values and provenance.
- CI passed **35 tests**, migration consistency, compilation and Django system checks.
- This is not a public launch. Production deployment, rate limiting, monitoring, source-term approvals and a full security review remain outstanding.


## Database hosting decision — 17 December 2026

Neon is the selected PostgreSQL host going forward. The current live database remains the existing Supabase-hosted PostgreSQL instance until a Neon project is provisioned and a verified migration is completed. Django uses standard PostgreSQL and the private DATABASE_URL setting, so application code does not require a vendor SDK. Use Django migrations on Neon; Supabase-specific provisioning SQL has been removed; Django migrations are the schema source of truth. No production secret has been switched.

## Raw data retention decision — 17 December 2026

The paid object-storage integration was removed from the application. Ingestion commands continue to write local raw files and verify their SHA-256 digest. GitHub Actions retains run artifacts for 90 days only. A durable raw archive and independent PostgreSQL backup/restore process remain future operational requirements and should be selected only after cost and restore testing.
