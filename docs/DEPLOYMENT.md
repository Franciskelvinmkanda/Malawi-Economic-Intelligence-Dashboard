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

- Neon project and migrated data exist, but Django and ingestion workflows have not been cut over.
- Vercel is selected for both the Django API and the future React frontend. The repository contains the Django API but does not yet contain a React application.
- The Vercel deployment is not yet connected or deployed. No production credentials have been changed.
- No production domain has been provided or connected to Cloudflare.
- Existing Supabase remains unchanged as the live database until the Neon cutover and recovery checks are complete.
- The former Render Blueprint has been removed. Render is not part of this deployment architecture.

## Vercel Django API

Vercel's native Python runtime supports Django. It detects the Django project through `manage.py`, the configured WSGI/ASGI application and Python dependencies. The current repository already exposes `config.wsgi.application`; do not add a custom server command, Gunicorn start command or unnecessary routing configuration unless a real deployment test demonstrates a need.

Create a Vercel project connected to `Naive16/Malawi-Economic-Intelligence-Dashboard`:

1. Set the project root to the repository root.
2. Allow Vercel to detect the Python/Django framework.
3. Use the repository's `requirements.txt`.
4. Add the private environment variables below to Preview and Production as appropriate.
5. Deploy a preview first and verify the health and read-only API endpoints before promoting it.

Required server-side environment variables:

- `DJANGO_SECRET_KEY`: a newly generated, private production Django secret.
- `DATABASE_URL`: Neon pooled connection string for the `meid_app` role, with `sslmode=require`.
- `DJANGO_DEBUG=false`.
- `DJANGO_ALLOWED_HOSTS`: comma-separated exact Vercel deployment hostnames and any configured API custom hostname. Include the Vercel preview hostname only in Preview, not as a wildcard.
- `DJANGO_SECURE_SSL_REDIRECT=true`.
- `DJANGO_SECURE_HSTS_SECONDS=31536000` after HTTPS and custom-domain behaviour has been verified.
- `DJANGO_CORS_ALLOWED_ORIGINS`: exact browser frontend origins, comma-separated. Leave unset until the frontend URL is known.
- `DB_CONN_MAX_AGE=0` for the current pooled Neon connection configuration.

Never prefix server-side secrets with `VITE_` or `NEXT_PUBLIC_`. Do not add `DATABASE_URL` or `DJANGO_SECRET_KEY` to frontend environment variables. Use separate Vercel Preview and Production values so preview deployments cannot accidentally write to the production database. Initially, point previews at a separate Neon branch if preview API testing requires a database.

The project has no React frontend yet. When it is added, it can be deployed as a second Vercel project from the same Git repository using the frontend subdirectory as its root directory. That keeps the frontend build and Django API deployment independent while preserving one repository. Set the browser-visible API base URL to the public HTTPS API origin only.

## Neon database and ingestion

Use the existing project and `meid` database. The Django application and GitHub Actions should use the least-privilege `meid_app` role and a pooled connection string with TLS. Keep `DB_CONN_MAX_AGE=0` for the current pooled connection setup.

The database migration is not complete until the manual GitHub Actions workflow `Verify Neon database readiness` passes with the Neon connection string supplied as the `MEID_DATABASE_URL` repository secret and the Django key supplied as `MEID_DJANGO_SECRET_KEY`. That workflow checks Django's production configuration, migration state and read-only API responses. It does not write observations or switch any secrets.

After readiness passes, update `MEID_DATABASE_URL` to Neon and run the four ingestion workflows one at a time. Verify successful and idempotent writes in Neon before setting Vercel's production `DATABASE_URL`. Keep Supabase available for rollback until an independent backup has been restored successfully.

GitHub Actions secrets required:

- `MEID_DATABASE_URL`: Neon pooled `meid_app` connection string.
- `MEID_DJANGO_SECRET_KEY`: Django secret used by the readiness and ingestion workflows.

The repository connection does not currently expose a GitHub Actions secret-write operation. Add these values through GitHub repository Settings → Secrets and variables → Actions. Do not put their values in source control or chat.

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

1. Merge and review this Vercel/Cloudflare deployment configuration.
2. Configure the GitHub Actions secrets and run `Verify Neon database readiness`.
3. Complete the Neon ingestion cutover and verify idempotency.
4. Configure Vercel Preview and Production environment variables.
5. Deploy the Django API to a Vercel preview and verify health, API filtering, CORS and database connectivity.
6. Promote the API to production only after the preview checks pass.
7. Build the React dashboard from the agreed visual reference and deploy it as a separate Vercel project.
8. Connect the chosen domain through Cloudflare and verify DNS, TLS, CORS, security rules and performance.
9. Configure independent database backups and test restoration before retiring Supabase.

No production traffic or credentials are changed by merging this configuration.