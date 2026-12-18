# MEID Dashboard

React + TypeScript frontend for the Malawi Economic Intelligence Dashboard.

## Local development

```bash
npm install
npm run dev
```

The Vite development server proxies `/api/*` to the production MEID API by default. Override the proxy target with `VITE_API_PROXY_TARGET` if needed.

## Build

```bash
npm run build
npm run preview
```

## Vercel deployment

Create a separate Vercel project linked to this repository and set its Root Directory to `frontend`.

Set the browser-visible environment variable:

- `VITE_API_BASE_URL=https://malawi-economic-intelligence-dashbo.vercel.app`

Then add the exact production frontend origin to the Django API project's `DJANGO_CORS_ALLOWED_ORIGINS` environment variable and redeploy the API. Do not expose `DATABASE_URL` or `DJANGO_SECRET_KEY` to the frontend.

The dashboard deliberately displays unavailable states when the API returns no approved observations. It does not contain sample economic values or fabricate daily data from monthly or annual series. Source registry names are shown with their current review status; the API publication gate remains authoritative.
