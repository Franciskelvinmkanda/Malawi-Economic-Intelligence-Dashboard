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

- Neon project and migrated data exist. The Neon readiness workflow passed on 18 December 2026.
- The Django API is deployed on Vercel and connected to the Neon main database for Production.
- Production health endpoint returns HTTP 200 and confirms the database connection.
- A separate Neon `vercel-preview` branch is configured for Vercel Preview deployments.
- Vercel SSO protection applies to Preview deployments only. Production is public because the API is intended to expose approved read-only economic data.
- The API currently returns empty public collections because all four registered sources remain in `review` status. This is intentional; sources must not be published until reuse and redistribution checks are completed.
- The repository does not yet contain a React frontend. Dashboard implementation waits for the agreed visual reference.
- No production custom domain has been provided or connected to Cloudflare.
- Existing Supabase remains available for rollback. Do not delete it until ingestion cutover, independent backup and restore verification are complete.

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

The project has no React frontend yet. When it is added, deploy it as a second Vercel project from the same Git repository using the frontend subdirectory as its root directory. Set the browser-visible API base URL to the public HTTPS API origin only and configure exact CORS origins.

## Neon database and ingestion

Use the existing Neon project and `meid` database. Django and GitHub Actions should use the least-privilege `meid_app` role and a pooled connection string with TLS. Use a direct connection for schema migrations and database dumps.

The manual GitHub Actions workflow `Verify Neon database readiness` passed. It checked Django production configuration, model/migration consistency and read-only API responses against Neon. The live Vercel health endpoint and read-only API routes have also been tested.

The next database rollout step is to run the ingestion workflows against Neon and verify successful, idempotent writes:

1. RBM daily exchange rates.
2. NSO monthly CPI.
3. NSO monthly trade.
4. World Bank historical indicators.

The repository's GitHub Actions secrets are `MEID_DATABASE_URL` and `MEID_DJANGO_SECRET_KEY`. Verify that `MEID_DATABASE_URL` points to the Neon pooled `meid_app` connection before running ingestion. The GitHub connection currently does not expose a workflow-dispatch action, so manual workflows must be started from GitHub Actions.

Keep Supabase available for rollback until an independent backup has been restored successfully. Do not delete the Supabase project as part of the initial cutover.

## Source approval and publication

All four current sources are registered with status `review`:

- World Bank Indicators API.
- Reserve Bank of Malawi daily exchange rates.
- National Statistical Office Malawi CPI.
- National Statistical Office Malawi international merchandise trade.

The API intentionally filters out sources that are not `approved`. Before changing source status, review dataset-specific licences, terms of use, reuse and redistribution rights, publisher attribution and any provisional-data restrictions. Do not approve a source solely to make the dashboard show values.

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

1. Run each ingestion workflow against Neon and verify its run records, data counts and idempotency.
2. Complete source reuse/redistribution review and approve only sources that pass.
3. Configure and verify independent database backups and a restore test.
4. Build the React dashboard from the agreed visual reference and deploy it as a separate Vercel project.
5. Connect the chosen domain through Cloudflare and verify DNS, TLS, CORS, security rules and performance.
6. Retire Supabase only after all cutover and recovery checks pass.

