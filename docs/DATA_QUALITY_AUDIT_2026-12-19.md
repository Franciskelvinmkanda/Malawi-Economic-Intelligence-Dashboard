# MEID data quality audit

Audit date: 19 December 2026  
Database: Neon, `meid` database, default `main` branch  
Scope: read-only inspection of the source registry, indicators, series, observations, revisions, ingestion runs and stored quality checks. No database rows were changed.

## Executive summary

The database contains 702 observations across four source registries, 126 indicators and 126 series. At the time of the initial database snapshot, all four sources were marked `review`. A separate source reuse review was completed on 19 December 2026: the World Bank WDI source and the two NSO published aggregate sources are now approved within documented scopes; RBM remains under review. See [the source reuse review](SOURCE_REUSE_REVIEW_2026-12-19.md). At the time of the initial database audit, the frontend explicitly requested `include_review=true`. Inspection of the unauthenticated API showed that this parameter exposed review records, creating a publication-gate bypass. A remediation has now been committed to this PR: the public API always filters to approved sources, the query parameter is ignored and the frontend no longer requests review data. The dashboard will remain empty until a source is approved.

The basic database integrity checks passed: no duplicate series-period groups, reversed observation periods, missing retrieval timestamps, invalid-length raw payload hashes or missing source URLs were found. There are 158 null observations, all in the six World Bank annual series. They are retained as null rather than converted to zero.

## Observation coverage

| Source | Series | Observations | Null values | Coverage |
|---|---:|---:|---:|---|
| National Statistical Office CPI | 3 | 39 | 0 | 13 monthly periods, Nov 2025–Nov 2026 |
| National Statistical Office trade | 3 | 39 | 0 | 13 monthly periods, Oct 2025–Oct 2026 |
| Reserve Bank of Malawi daily rates | 114 | 228 | 0 | 114 series across 17–18 Dec 2026 |
| World Bank Indicators API | 6 | 396 | 158 | 66 annual periods per series, 1960–2025 |
| **Total** | **126** | **702** | **158** | |

The RBM records represent 38 currency rows, each with buying, middle and selling rates, for each of the two observed publication dates. The stored series preserve the daily frequency.

### World Bank nulls and freshness

The six World Bank series each contain 66 annual rows. Null counts by indicator are:

| Indicator | Null rows | Latest non-null period |
|---|---:|---|
| Inflation, consumer prices (annual %) | 21 | 2025 |
| Exports of goods and services (current US$) | 57 | 2025 |
| Imports of goods and services (current US$) | 57 | 2025 |
| Agriculture value added (% of GDP) | 20 | 2025 |
| GDP growth (annual %) | 1 | 2025 |
| Official exchange rate (LCU per US$, period average) | 2 | 2023 |

The null values are provider gaps and remain null. The World Bank exchange-rate series is materially older than the other five series and should be visibly dated if used in analysis. Do not present it as a current exchange rate or combine it with the RBM daily quote.

### NSO CPI

All three CPI series contain 13 monthly observations from November 2025 through November 2026. The latest stored November 2026 values are headline inflation 18.1%, food inflation 12.9% and non-food inflation 27.1%. The observations are marked `official_published`; the source registry remains `review` pending reuse and redistribution clarification.

### NSO merchandise trade

Exports, imports and trade balance each contain 13 monthly observations from October 2025 through October 2026. The latest October 2026 values are exports US$149.0 million, imports US$387.9 million and trade balance -US$238.9 million. They are explicitly marked provisional. The source documentation records exports as FOB and imports as CIF.

The identity exports minus imports was checked for all 13 periods. Four periods differ from the stored rounded trade balance by US$0.1 million; the maximum absolute difference is US$0.1 million. The parser's reconciliation tolerance is US$0.5 million, so all periods are within the implemented tolerance. Keep the provisional label and do not imply exact reconciliation beyond the published rounding precision.

## Indicator catalogue balance

The 126 indicators are grouped into five categories:

| Category | Indicators |
|---|---:|
| Currency | 115 |
| Trade | 5 |
| Prices | 4 |
| Agriculture | 1 |
| National accounts | 1 |

Currency represents about 91% of the catalogue because the RBM feed creates separate indicators for each currency and quote type. The other categories have much thinner coverage. There are currently no registered labour, fiscal or monetary-condition indicators. Sector pages should show this uneven coverage honestly rather than imply that all parts of the economy are equally represented.

## Integrity and quality checks

| Check | Result |
|---|---:|
| Duplicate series-period groups | 0 |
| Reversed observation periods | 0 |
| Missing retrieval timestamps | 0 |
| Missing or invalid-length raw payload hashes | 0 |
| Missing source URLs | 0 |
| Null observation values | 158 |
| Observation revisions with differing previous and revised values | 0 |

The database contains 45 stored ingestion quality checks: 30 passed and 15 warnings; none failed. The 15 warnings are `null_observations_present` checks associated with retained provider nulls. They are not evidence that nulls were converted to zero or that the ingestion parser failed.

## Revision audit finding

There are 109 revision rows, all associated with the World Bank source. Every row has the same `previous_value` and `revised_value`; there are zero actual value differences in these revision records. The repository's earlier audit notes identify these as false-positive revisions caused by decimal precision comparison before normalization was corrected.

These rows have been retained for audit history. Do not delete or rewrite them as part of this dashboard work. Any future revision reporting should distinguish no-op revision records from actual value changes.

## Ingestion reliability

The database contains 47 ingestion runs: 30 successful and 17 failed.

- World Bank: 15 successful and 15 failed runs. The recorded failures are upstream HTTP 502 responses and request timeouts.
- RBM: 6 successful and 2 failed runs. The two failures are earlier parser attempts that could not identify the publication date; later parser runs succeeded.
- NSO CPI: 5 successful runs.
- NSO trade: 4 successful runs.

The failed runs are retained for audit. The latest successful ingestion run in the snapshot is an RBM run on 18 December 2026. The World Bank API failures remain an operational reliability issue, even though historical observations are already stored.

## Source approval and publication boundary

At the initial database snapshot, all four registered sources were `review`. Following the separate source reuse review, three sources have since been approved within documented scopes and RBM remains under review. The original frontend and API allowed `include_review=true` to expose those records without authentication. This was identified as a publication-gate bypass during this audit. The current PR changes the API to always return approved sources only, ignores the `include_review` parameter and removes review-mode requests from the frontend. These code changes are not yet merged or deployed. A source being under review is not the same as an observation being provisional:

- `source_approval_status` describes whether the source is approved for API publication.
- `source_status` describes the provider's observation status, such as `official_published` or `provisional`.

Keep those labels separate throughout the interface. In particular, NSO trade observations remain provisional even though the NSO source is approved for redistribution of published aggregate statistics.

## Actions

1. Maintain the three documented approvals within their exact dataset scopes; keep RBM under review until written reuse permission is obtained.
2. Keep the World Bank nulls visible as unavailable values; do not fill or interpolate them.
3. Display the World Bank exchange-rate series' 2023 latest non-null period clearly and avoid treating it as current.
4. Keep the NSO trade figures marked provisional and preserve the FOB/CIF methodology note.
5. Preserve the 109 no-op revision rows for audit, but exclude them from counts of actual value changes.
6. Monitor World Bank upstream 502/timeouts and retain failed ingestion runs.
7. Keep the public dashboard and API restricted to approved sources. Do not restore an unauthenticated review-mode parameter; use a separately authenticated internal workflow if review data must be inspected.

This audit is a snapshot of stored database records and checks. It does not independently verify the upstream publisher's current website, the legal status of reuse permissions, or the completeness of raw provider archives.
