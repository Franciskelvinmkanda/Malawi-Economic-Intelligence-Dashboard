# Phase completion report

## Phase 1 — Foundation

**Implementation complete; Supabase schema provisioned and verified.**

Implemented:
- Django project structure and environment-based PostgreSQL configuration with SSL.
- Source, indicator, series, observation, observation revision, ingestion run and data-quality models.
- Initial schema migrations, including first-seen timestamp support.
- Health endpoint and environment template.
- Architecture, data policy, roadmap and project documentation.
- Seven operational tables provisioned in the MEID Supabase project.
- RLS enabled on operational tables; public `anon` and `authenticated` roles have no table grants or policies. Default privileges for future owner-created tables, sequences and functions are also restricted. Django is expected to connect through a private server-side database credential.

Verification:
- The latest GitHub Actions run at `aec35090846297c2d73933a38b48f2d6d8b30452` passed: Python compilation, `makemigrations --check --dry-run`, SQLite migration application, **13 tests passed**, and Django system checks reported no issues.
- Supabase table inspection confirmed all seven operational tables, expected columns, primary keys and foreign-key relationships.
- The initial World Bank catalogue is seeded in Supabase: one source, six indicators and six annual series. The source remains under review pending dataset-specific methodology and reuse-term checks.
- Five versioned Supabase SQL migrations are tracked in the repository and applied to the project, covering the initial schema, first-seen timestamp, catalogue seed, event-function access and restrictive default privileges.
- Security advisors no longer report publicly executable security-definer functions. The eight RLS-without-policy informational findings are expected for the private backend-only operational tables; public client roles have no table grants.

Outstanding operational work:
- Configure the deployed Django runtime and private `DATABASE_URL` secret.
- Configure durable raw-response storage and backups before production operation.
- Configure production connection pooling based on the Django runtime and Supabase connection type.

## Phase 2 — Initial data pipeline

**Implementation complete for the initial World Bank annual connector; automated tests are in place. The latest changes still require a fresh CI run, and live end-to-end provider-to-Supabase ingestion is not yet verified.**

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
- Last verified CI run at commit `04bde8f5995aaf73f3d3c11ba37fee8ff7928cd2`: **10 tests passed**, migration consistency passed, migrations applied and Django system checks reported no issues. Subsequent first-seen timestamp and test changes still require a fresh CI run before merge.
- The Supabase database schema and initial indicator catalogue are provisioned. No economic observations have yet been loaded into the project.
- A manual GitHub Actions ingestion workflow is provided. Before it can run, add repository Actions secrets `MEID_DATABASE_URL` and `MEID_DJANGO_SECRET_KEY`. It uploads raw response files as a 90-day workflow artifact; this is a temporary transfer/inspection mechanism, not a long-term archive. A live World Bank-to-Supabase run has not yet been completed.

## Important limits

- The initial connector is annual and uses international World Bank data; it is not a real-time feed.
- Source-level `lastupdated` is not a dataset-specific publication date. Publication/vintage metadata must only be displayed when the provider supplies it.
- Full as-of reconstruction is based on the system's first-seen and detected revision timestamps; it does not claim to reconstruct provider publication vintages that the provider never exposes.
- Raw archives currently write to the configured runtime filesystem. Production must use durable storage with retention and backup controls.
- No React frontend, public read-only API, user authentication, production deployment, scheduled ingestion or production monitoring is part of these two phases.


## Phase 3 — RBM daily exchange rates

**Code merged to main; automated CI passed; live RBM ingestion is pending.**

- Official publisher selected: RBM Major Rates page. IMF metadata independently confirms daily RBM publication.
- Added a parser for the dated HTML table and a Django command that stores buying, middle and selling as separate daily series.
- Added raw HTML SHA-256 archiving, same-date revision handling, quality checks and a weekday scheduled workflow.
- The page does not expose a publication timestamp in the inspected data; the connector leaves `source_published_at` null.
- Source remains under review for reuse/redistribution terms. The publisher identity is verified, but a formal machine API contract has not been established.
- New tests cover parsing, invalid tables, duplicate currencies, retry behaviour, persistence, idempotency and revisions.
- PR #3 merged as commit `e7ee54efb4431fd11a4f2579befb8a5e549f019f`.
- GitHub Actions CI passed: **18 tests passed**, Python compilation, migration consistency, SQLite migrations and Django system checks all succeeded.
- PR #4 added a narrow main-branch push trigger for RBM connector/workflow changes and was merged as `181fe466616d778daa36e15c4e53af3d699fab60`.
- Live RBM-to-Supabase ingestion succeeded on 17 December 2026: 38 currencies × 3 rate types = **114 observations** and 114 daily series, all for the RBM publication date 17 December 2026.
- Supabase verification confirmed one successful RBM run, 114 inserted observations, zero revisions on the first load and one passing data-quality check.
- USD values stored: buying MWK 1,717.0236; middle MWK 1,734.0118; selling MWK 1,751.0000. EUR middle: MWK 1,906.9465.
- The raw HTML artifact was uploaded to GitHub Actions artifact storage with a 90-day expiry (17 March 2027). This is verified run evidence, not the long-term raw archive solution.
- Two earlier RBM attempts failed before data persistence because the parser initially expected the date in a heading. The archived live HTML revealed the date span, the parser was corrected, CI passed again, and the final run succeeded.
