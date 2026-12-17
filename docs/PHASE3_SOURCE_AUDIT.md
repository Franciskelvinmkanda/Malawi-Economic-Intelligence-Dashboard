# Phase 3 — Malawi Economic Data Source Audit

## Outcome
Initial source discovery is complete. The authoritative source registry is in SOURCE_REGISTRY.md. No new provider is yet approved for automated production ingestion.

## Findings

### Reserve Bank of Malawi
The RBM Financial Data catalogue lists exchange-rate files by month and upload date, plus separate categories for interest rates, monetary survey and monetary-authority statistics. The RBM inflation page exposes a monthly table containing overall, food and non-food CPI and inflation.

The RBM website also has a distinct Daily Foreign Bureaux Rates page. This is not automatically equivalent to the official exchange-rate series. It remains a separate candidate until methodology and rate definitions are confirmed.

### National Statistical Office
The NSO publications catalogue includes CPI reports, trade balance, national accounts, producer price index and industrial production. It also distinguishes monthly and quarterly bulletins. The catalogue contains Excel and PDF resources, but canonical files and reuse conditions must be checked before automating extraction.

### Ministry of Finance and Economic Affairs
The official catalogue exposes quarterly debt bulletins, mid-year and annual debt reports, annual economic reports, budget statements and quarterly budget-performance reports. These are primarily document-based sources; ingestion should begin with reviewed document extraction, not brittle assumptions about PDF layout.

## Implementation decision
Do not write a scraper against a search-result snippet or an inaccessible attachment. Before building a provider connector, obtain representative original files and verify:
- content type and file structure;
- date and period conventions;
- series names, units and rate definitions;
- base years and methodology;
- provisional/final status and revision history;
- publication date versus observation period;
- licence, terms and permitted reuse;
- repeatability of the retrieval URL.

RBM monthly inflation is the strongest first candidate because its official page exposes a structured monthly table. The raw HTML response and full detailed-figures download must still be inspected and captured as test fixtures before implementation.

## Live ingestion incident
On 2026-12-17, GitHub Actions connected to Supabase and confirmed Django migrations were current. World Bank ingestion then failed for all six indicators because upstream api.worldbank.org requests returned a read timeout and HTTP 502 responses. This is an upstream availability failure, not a database connection or schema failure.

Supabase currently contains six failed ingestion-run records and zero economic observations. Do not report the pipeline as successfully populated. Retry only after checking provider availability and improving bounded retry/timeout settings.

## Exit criteria
- [x] Official RBM, NSO and Ministry of Finance dataset catalogues identified.
- [x] Actual observed frequencies, access methods, priorities and verification gaps recorded.
- [x] Candidate datasets ranked for implementation.
- [x] Access and legal-verification gaps documented.
- [ ] Representative source files captured and hashed as test fixtures.
- [ ] Dataset-specific terms and methodologies reviewed.
- [ ] First RBM importer implemented with parser tests and live validation.
- [ ] NSO CPI/trade importers implemented after canonical files are verified.
- [ ] Ministry of Finance document extraction workflow implemented with human review.
