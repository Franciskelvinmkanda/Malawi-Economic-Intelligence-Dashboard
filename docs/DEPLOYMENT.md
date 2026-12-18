# Deployment architecture and setup

## Target architecture

| Component | Platform | Responsibility |
|---|---|---|
| Frontend | Vercel | React dashboard, chart rendering and browser interactions |
| Backend | Render | Django REST API, data access and application logic |
| Database | Neon | PostgreSQL catalogue, observations, revisions and ingestion history |
| DNS and edge security | Cloudflare | DNS, TLS configuration, DDoS protection and eligible WAF rules |
| CI and scheduled ingestion | GitHub Actions | Tests and provider ingestion workflows |

Django remains the only application API and owns ingestion and business logic. The browser must never connect directly to Neon or receive a database credential.

## Current implementation state

- Neon project and migrated data exist, but Django and ingestion workflows have not been cut over.
- `render.yaml` defines the proposed Render API service. A Render Blueprint was created, but its first plan is blocked because the Render workspace needs payment information (`need_payment_info`). No Render service has been created or deployed. Blueprint ID: `exs-dcie9bq9lscs73dfejn0`.
- The repository does not yet contain a React frontend. Vercel deployment is intentionally deferred until the frontend project and its visual design are ready.
- No production domain has been provided or connected to Cloudflare.
- Existing Supabase remains unchanged as the live database until the Neon cutover and recovery checks are complete.

## Render backend

The Render Blueprint defines a Python web service in Ohio, close to the Neon project's AWS us-east-2 region. It uses a Starter instance to avoid the sleep behaviour of a free web service. Applying this Blueprint creates a billable resource; review the current Render price before approving it.

The Blueprint is configured with auto-deploy disabled. It runs Django migrations as a pre-deploy step and uses `/api/health/` as its health check.

Required private environment variables:

- `DJANGO_SECRET_KEY`: a newly generated production Django secret.
- `DATABASE_URL`: Neon pooled connection string for the `meid_app` role, with `sslmode=require`.
- `DJANGO_CORS_ALLOWED_ORIGINS`: exact Vercel production origin(s), comma-separated. Leave unset until the frontend domain is known.

The Blueprint sets `DJANGO_ALLOWED_HOSTS` to the Render service hostname. Add any API custom domain there after it is configured. Do not put `DATABASE_URL` in a Vercel variable or any `VITE_*` variable.

## Neon database

Use the existing project and `meid` database. The application and GitHub Actions should use the least-privilege `meid_app` role and a pooled connection string with TLS. Keep `DB_CONN_MAX_AGE=0` for the current pooled connection setup.

The database migration is not complete until the manual GitHub Actions workflow `Verify Neon database readiness` passes with the Neon connection string supplied as the `MEID_DATABASE_URL` repository secret and the Django key supplied as `MEID_DJANGO_SECRET_KEY`. That workflow checks Django's production configuration, migration state and read-only API responses. It does not write observations or switch any secrets.

After readiness passes, update `MEID_DATABASE_URL` to Neon and run the four ingestion workflows one at a time. Verify successful and idempotent writes in Neon before updating the Render runtime's `DATABASE_URL`. Keep Supabase available for rollback until an independent backup has been restored successfully.

## Vercel frontend

Vercel deployment is deferred because there is no React application in this repository yet. Once the React app is created:

1. Import the repository into Vercel.
2. Set the project root to the actual frontend directory.
3. Configure the framework preset and build command based on the selected React toolchain.
4. Set a public frontend variable such as `VITE_API_BASE_URL` to the API's HTTPS origin.
5. Add the exact Vercel production origin to Render's `DJANGO_CORS_ALLOWED_ORIGINS`.
6. Test all read-only API routes from the deployed frontend.

Only public API URLs belong in browser variables. Never expose a database URL, Django secret or provider API key.

## Cloudflare DNS and edge security

Cloudflare will manage the domain's authoritative DNS and edge controls after the domain is selected. The intended arrangement is a frontend hostname routed to Vercel and an API hostname routed to Render.

Add the custom domains at Vercel and Render first, then create the DNS records each provider specifies. Start with DNS-only records while provider domain ownership and TLS certificates are verified. Enable Cloudflare proxying only after HTTPS, redirects, health checks and origin behaviour have been tested. Use Full (strict) TLS when the origin certificate is valid.

Enable the available DDoS protection and suitable WAF rules. Apply rate limits conservatively to public API paths and monitor false positives. Feature availability and quotas depend on the Cloudflare plan; do not assume every rate-limiting or managed-WAF feature is included in Free.

## Rollout order

1. Merge and review this infrastructure configuration.
2. Run `Verify Neon database readiness` after the two GitHub Actions secrets are configured.
3. Complete the Neon ingestion cutover and verify idempotency.
4. Approve and apply the Render Blueprint after reviewing its paid Starter plan and supplying private environment values.
5. Verify the deployed health endpoint and API responses.
6. Build the React dashboard from the agreed visual reference and deploy it to Vercel.
7. Connect the chosen domain through Cloudflare and verify TLS, CORS, security rules and performance.
8. Configure independent database backups and test restoration before retiring Supabase.

No production traffic or credentials are changed by adding this configuration to the repository.
