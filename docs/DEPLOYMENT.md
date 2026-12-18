# Deployment architecture and setup

## Target architecture

| Component | Platform | Responsibility |
|---|---|---|
| Frontend | Vercel | React dashboard, chart rendering and browser interactions |
| Backend | Vercel | Django REST API and application logic using the native Python runtime |
| Database | Neon | PostgreSQL catalogue, observations, revisions and ingestion history |
| DNS and edge security | Cloudflare | Authoritative DNS, TLS controls, DDoS protection and eligible WAF rules |
| CI and scheduled ingestion | GitHub Actions | Tests and provider ingestion workflows |

Django remains the only application API and owns ingestion and business logic. The browser must never connect directly to Neon or receive a database credential. GitHub Actions remains responsible for scheduled data ingestion; Vercel request handlers are not used as scheduled ingestion workers.

## Current implementation state

- Neon project and migrated data are live. The Neon readiness workflow and production API health check passed on 18 December 2026.
- The Django API is deployed on Vercel and connected to the Neon main database for Production.
- Production health endpoint returns HTTP 200 and confirms the database connection.
- A separate Neon `vercel-preview` branch is configured for Vercel Preview deployments.
- Vercel SSO protection applies to Preview deployments only. Production is public because the API is intended to expose approved read-only economic data.
- The Neon main database currently contains 4 sources, 126 indicators, 126 series, 702 observations, 109 observation revisions, 46 ingestion runs and 44 quality checks.
- The initial Neon cutover ingestion completed successfully: RBM 114 new observations; NSO CPI and trade each revalidated 39 records; six World Bank indicator runs revalidated 396 records. Existing NSO and World Bank observations were not duplicated.
- A manual Neon snapshot was created and restored to a separate verification branch. All operational table counts matched the source snapshot. The snapshot is retained until 17 January 2027.
- Scheduled snapshot creation is not enabled for this Neon project plan. An independent off-provider backup remains outstanding.
- All four registered sources remain in `review` status. The API intentionally returns empty public collections until dataset-level reuse and redistribution checks are completed.
- The React + TypeScript dashboard is implemented in `frontend/`. It is not deployed yet; create a separate Vercel project with Root Directory `frontend`.
- No production custom domain has been provided or connected to Cloudflare.
- Existing Supabase remains available for rollback. Do not delete it until independent backup and final cutover checks are complete.

## Vercel Django API

Vercel's native Python runtime supports Django. It detects the Django project through `manage.py`, the configured WSGI/ASGI application and Python dependencies. The repository exposes `config.wsgi.application` and uses `requirements.txt`.

The Vercel project is linked to `Naive16/Malawi-Economic-Intelligence-Dashboard` with the repository root as its project root.

Production API base URL:

- `https://malawi-economic-intelligence-dashbo.vercel.app`

Health endpoint:

- `/api/health/`

Read-only endpoints:

- `/api/v1/sources/`
- `/api/v1/indicators/`
- `/api/v1/series/`
- `/api/v1/observations/`

The health endpoint and all four read-only routes have been tested against Production. The health endpoint confirms the Neon connection. The data routes return HTTP 200 with empty results because no source has yet passed the public redistribution approval gate.

### Environment variables

The Vercel project has separate Preview and Production values for:

- `DJANGO_SECRET_KEY`: environment-specific encrypted Django signing secret.
- `DATABASE_URL`: Neon pooled connection string for the `meid_app` role, with `sslmode=require`.
- `DJANGO_DEBUG=false`.
- `DJANGO_ALLOWED_HOSTS`: exact stable Vercel hostnames. Django also adds the exact Vercel-provided `VERCEL_URL` hostname at runtime; no wildcard hosts are used.
- `DJANGO_SECURE_SSL_REDIRECT=true`.
- `DJANGO_SECURE_HSTS_SECONDS=0` until the custom domain and HTTPS behaviour are reviewed. Vercel currently supplies its own HSTS response header.
- `DB_CONN_MAX_AGE=0` for the current pooled Neon connection configuration.

Preview uses the separate Neon `vercel-preview` branch. Production uses the Neon `main` branch. Never expose `DATABASE_URL` or `DJANGO_SECRET_KEY` to the browser or prefix them with `VITE_` or `NEXT_PUBLIC_`.

The React frontend is deployed separately from the Django API. Create a second Vercel project from this repository with Root Directory `frontend`. Set `VITE_API_BASE_URL=https://malawi-economic-intelligence-dashbo.vercel.app`. Add the exact frontend production origin to the Django API project's `DJANGO_CORS_ALLOWED_ORIGINS` and redeploy the API. Never expose database credentials or Django secrets to the browser.

## Neon database and ingestion

Use the existing Neon project and `meid` database. Django and GitHub Actions should use the least-privilege `meid_app` role and a pooled connection string with TLS. Use a direct connection for schema migrations and database dumps.

The manual GitHub Actions workflow `Verify Neon database readiness` passed. The consolidated `Neon data cutover ingestion` workflow also completed successfully against the Neon main database, including all four provider feeds. Raw responses are retained as GitHub Actions artifacts for 90 days.

Automated ingestion schedules:

- RBM official daily exchange rates: weekdays.
- NSO CPI: scheduled release checks on the 16th and 20th of each month.
- NSO trade: scheduled release checks on the 17th and 22nd of each month.
- World Bank WDI: monthly refresh on the 16th; the data remains annual-frequency and is not expanded into daily observations.

The repository's GitHub Actions secrets are `MEID_DATABASE_URL` and `MEID_DJANGO_SECRET_KEY`. These have been configured to use Neon.

A manual Neon snapshot has been restored to a separate branch and all table counts matched. This is a same-provider recovery test, not an independent off-provider backup. Scheduled snapshots are not enabled on the current Neon plan. Keep Supabase available until an independent backup and final rollback plan are in place.

## Source approval and publication

All four current sources are registered with status `review`:

- World Bank Indicators API.
- Reserve Bank of Malawi daily exchange rates.
- National Statistical Office Malawi CPI.
- National Statistical Office Malawi international merchandise trade.

The API intentionally filters out sources that are not `approved`. Before changing source status, review dataset-level licences, terms of use, reuse and redistribution rights, publisher attribution and any provisional-data restrictions. Do not approve a source solely to make the dashboard show values.

## Cloudflare DNS and edge security

Cloudflare will manage the domain's authoritative DNS and edge controls after the domain is selected.

1. Add the custom domain to the relevant Vercel project and follow the exact DNS records Vercel provides.
2. Create those records in Cloudflare DNS. Start with DNS-only mode while domain ownership and Vercel TLS validation complete.
3. Verify HTTPS, redirects, health checks and API behaviour.
4. If Cloudflare proxying is enabled, test it explicitly with Vercel's custom-domain configuration. Keep caching disabled or bypassed for dynamic API responses unless response headers and cache keys have been deliberately designed.
5. Use Full (strict) TLS when the origin certificate is valid.
6. Enable the available DDoS protections and carefully scoped WAF rules. Apply rate limits conservatively to public API paths and monitor false positives.

Cloudflare plan features and quotas vary. Do not assume every managed-WAF or rate-limiting feature is included in the Free plan. No DNS records can be created until the domain is selected and its current DNS zone is accessible.

## Remaining rollout order

1. Complete dataset-level source approval; publish only sources whose reuse conditions are confirmed.
2. Configure independent off-provider backups and test a restore.
3. Build the React dashboard from the agreed visual reference and deploy it as a separate Vercel project.
4. Connect the chosen domain through Cloudflare and verify DNS, TLS, CORS, security rules and performance.
5. Retire Supabase only after all cutover and recovery checks pass.
