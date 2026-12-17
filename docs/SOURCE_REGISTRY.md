# Malawi Economic Data Source Registry

Last reviewed: 2026-12-17

This registry controls which datasets MEID may ingest. Listing a dataset does not approve it for publication. Dataset-level approval requires verification of publisher, methodology, units, actual frequency, historical coverage, reuse terms and repeatable retrieval.

## Status definitions
- **Approved** — publisher, dataset, method, frequency, methodology and reuse terms reviewed for production ingestion.
- **Under review** — credible official dataset identified, but technical, methodological or legal checks remain.
- **Rejected** — unsuitable, untraceable or superseded source; retain the decision and reason.

## Dataset register

| Institution | Dataset | Official entry point | Observed frequency / coverage | Access method observed | Status | Next verification |
|---|---|---|---|---|---|---|
| Reserve Bank of Malawi (RBM) | Inflation: headline, food and non-food CPI and inflation | https://www.rbm.mw/Statistics/InflationRates | Monthly; long historical table | HTML table; detailed-figures link | Under review | Inspect raw response and detailed download; verify CPI base, definitions, units, release date and revisions |
| RBM | Exchange rates | https://www.rbm.mw/Statistics/FinancialData/ | Monthly exchange-rate files listed with upload dates | Downloadable files linked from HTML catalogue | Under review | Inspect workbook sheets, rate definitions, currencies, monthly period convention and historical coverage |
| RBM | Daily foreign bureaux rates | https://www.rbm.mw/FinancialMarkets/ | Separate daily page exists; underlying data not verified | Page/download access not verified | Under review | Determine whether this is a bureaux quote or official reference rate; never merge the two |
| RBM | Interest rates | https://www.rbm.mw/Statistics/FinancialData/ | Dataset-specific cadence not verified | Linked financial data files | Under review | Inspect file metadata, units and definitions |
| RBM | Monetary survey and monetary-authority statistics | https://www.rbm.mw/Statistics/FinancialData/ | Dataset-specific cadence not verified | Linked financial data files | Under review | Inspect structure, units, coverage and release schedule |
| National Statistical Office (NSO) | Consumer Price Index and inflation | https://nsomalawi.mw/publications/ | Monthly publications; historical catalogue spans multiple years | Reports and PDF/Excel/Word resources | Under review | Select canonical CPI workbook or stats flash; compare definitions and values with RBM |
| NSO | International merchandise trade / trade balance | https://nsomalawi.mw/publications/ | Monthly reports present in catalogue | Reports and downloadable files | Under review | Verify monthly coverage, valuation basis, commodity/country breakdown and machine-readable files |
| NSO | National accounts / GDP | https://nsomalawi.mw/publications/ | Annual and quarterly publication types; exact series cadence varies | Reports and downloadable resources | Under review | Identify official tables, base year, current/constant prices, provisional/final status and revisions |
| NSO | Producer Price Index and industrial production | https://nsomalawi.mw/publications/ | Quarterly releases observed for some reports | Reports and downloadable resources | Under review | Verify exact frequency, base period, classification and data tables |
| Ministry of Finance and Economic Affairs | Public debt and debt bulletins | https://finance.gov.mw/index.php/resources/reports/debt-and-aid | Quarterly, mid-year and annual reports observed | PDF attachments in official catalogue | Under review | Inspect tables and establish controlled extraction/review |
| Ministry of Finance and Economic Affairs | Budget statements and fiscal reports | https://finance.gov.mw/index.php/resources/budget-statements?page=1 | Annual budget cycle; quarterly performance reports separately listed | PDF and document attachments | Under review | Identify machine-readable execution tables and fiscal-year conventions |

## Source selection rules
1. Prefer the original publishing institution over republished or aggregated copies.
2. Preserve provider frequency; never turn monthly values into daily observations.
3. Keep distinct rate definitions in separate indicators/series (official reference, bureaux, buying, selling and middle).
4. Store observation period separately from publication, retrieval and provider-update timestamps.
5. Preserve raw downloaded bytes and SHA-256 hash before parsing.
6. Retain nulls and report rejected rows; never replace missing values with zero.
7. Record provisional, revised and final status when supplied.
8. Do not mark a dataset approved until its reuse terms and methodology have been reviewed.
9. Use secondary sources for discovery and cross-checking, not as silent replacements.
10. A failed fetch must create a failed ingestion record and must never make old data appear newly updated.

## Priority
1. RBM monthly inflation table and monthly exchange-rate files.
2. NSO monthly CPI and monthly trade statistics.
3. RBM interest rates and monetary statistics.
4. NSO national accounts, industrial production and producer prices.
5. Ministry of Finance public debt and budget execution.

## Verified facts and limitations (2026-12-17)
- RBM Financial Data lists monthly exchange-rate files and upload dates. It is not evidence of a daily official exchange-rate API.
- RBM has a separate Daily Foreign Bureaux Rates page. Its rate definition must be established before ingestion.
- RBM inflation exposes a monthly table with overall, food and non-food CPI and inflation fields.
- NSO catalogue includes monthly bulletins and economic statistics reports covering CPI, trade balance, national accounts, producer price index and industrial production.
- Ministry of Finance catalogue includes debt bulletins, annual debt reports, budget statements and quarterly budget-performance reports.
- These pages establish dataset discovery, not legal reuse permission or a stable API contract. Automated ingestion remains blocked until raw formats and terms are inspected.
