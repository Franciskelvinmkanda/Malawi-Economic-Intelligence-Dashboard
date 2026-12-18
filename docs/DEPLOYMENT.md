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

- Neon project and migrated data exist. The Neon readiness workflow has passed, but ingestion cutover is still being verified.
- Vercel is selected for both the Django API and the future React frontend. The repository contains the Django API but does not yet contain a React application.
- The Django API Vercel project is linked to the GitHub repository. Preview deployment and environment configuration are in progress.
- No production domain has been provided or connected to Cloudflare.
- Existing Supabase remains available for rollback until the Neon cutover and recovery checks are complete.

## Vercel Django API

Vercel's native Python runtime supports Django. It detects the Django project through `manage.py`, the configured WSGI/ASGI application and Python dependencies. The current repository already exposes `config.wsgi.application`; do not add a custom server command, Gunicorn start command or unnecessary routing configuration unless a real deployment test demonstrates a need.

The Vercel project is connected to `Naive16/Malawi-Economic-Intelligence-Dashboard` with the repository root as its project root. Vercel should detect the Python/Django framework and install the repository's `requirements.txt`.

Required server-side environment variables:

- `DJANGO_SECRET_KEY`: a newly generated, private production Django secret.
- `DATABASE_URL`: Neon pooled connection string for the `meid_app` role, with `sslmode=require`.
- `DJANGO_DEBUG=false`.
- `DJANGO_ALLOWED_HOSTS`: comma-separated exact stable Vercel project hostname and any configured API custom hostname. The application also adds Vercel's system-provided `VERCEL_URL` deployment hostname at runtime, avoiding wildcard hosts for unique preview URLs.
- `DJANGO_SECURE_SSL_REDIRECT=true`.
- `DJANGO_SECURE_HSTS_SECONDS=31536000` only after HTTPS and custom-domain behaviour has been verified.
- `DJANGO_CORS_ALLOWED_ORIGINS`: exact browser frontend origins, comma-separated. Leave unset until the frontend URL is known.
- `DB_CONN_MAX_AGE=0` for the current pooled Neon connection configuration.

Never prefix server-side secrets with `VITE_` or `NEXT_PUBLIC_`. Do not add `DATABASE_URL` or `DJANGO_SECRET_KEY` to frontend environment variables. Use separate Vercel Preview and Production values so preview deployments cannot write to the production database. Preview uses the separate Neon `vercel-preview` branch; Production uses the Neon `main` branch.

The project has no React frontend yet. When it is added, it can be deployed as a second Vercel project from the same Git repository using the frontend subdirectory as its root directory. That keeps the frontend build and Django API deployment independent while preserving one repository. Set the browser-visible API base URL to the public HTTPS API origin only.

## Neon database and ingestion

Use the existing Neon project and `meid` database. The Django application and GitHub Actions should use the least-privilege `meid_app` role and a pooled connection string with TLS. Keep `DB_CONN_MAX_AGE=0` for the current pooled connection setup.

The manual GitHub Actions workflow `Verify Neon database readiness` has passed. It checks Django's production configuration, migration state and read-only API responses. It does not write observations or switch any secrets.

The repository's GitHub Actions secret `MEID_DATABASE_URL` should point to Neon before scheduled ingestion is treated as cut over. Run the four ingestion workflows one at a time and verify successful, idempotent writes in Neon. Keep Supabase available for rollback until an independent backup has been restored successfully.

GitHub Actions secrets required:

- `MEID_DATABASE_URL`: Neon pooled `meid_app` connection string.
- `MEID_DJANGO_SECRET_KEY`: private Django secret used by readiness and ingestion workflows.

The repository connection does not currently expose a GitHub Actions secret-write operation. Add or rotate these values through GitHub repository Settings → Secrets and variables → Actions. Do not put their values in source control or chat.

## Cloudflare DNS and edge security

Cloudflare will manage the domain's authoritative DNS and edge controls after the domain is selected.

1. Add the custom domain to the relevant Vercel project and follow the exact DNS records Vercel provides.
2. Create those records in Cloudflare DNS. Start with DNS-only mode while domain ownership and Vercel TLS validation complete.
3. Verify HTTPS, redirects, health checks and API behaviour.
4. If Cloudflare proxying is enabled, test it explicitly with Vercel's custom-domain configuration. Keep caching disabled or bypassed for dynamic API responses unless response headers and cache keys have been deliberately designed.
5. Use Full (strict) TLS when the origin certificate is valid.
6. Enable the available DDoS protections and carefully scoped WAF rules. Apply rate limits conservatively to public API paths and monitor false positives.

Cloudflare plan features and quotas vary. Do not assume every managed-WAF or rate-limiting feature is included in the Free plan. No DNS records can be created until the domain is selected and its current DNS zone is accessible.

## Rollout order

1. Merge and review the Vercel deployment configuration.
2. Confirm GitHub Actions secrets and Neon readiness.
3. Complete the Neon ingestion cutover and verify idempotency.
4. Configure Vercel Preview and Production environment variables.
5. Deploy the Django API to a Vercel preview and verify health, API filtering, CORS and database connectivity.
6. Promote the API to production only after the preview checks pass.
7. Build the React dashboard from the agreed visual reference and deploy it as a separate Vercel project.
8. Connect the chosen domain through Cloudflare and verify DNS, TLS, CORS, security rules and performance.
9. Configure independent database backups and test restoration before retiring Supabase.

No production traffic or credentials are changed by merging this configuration.
