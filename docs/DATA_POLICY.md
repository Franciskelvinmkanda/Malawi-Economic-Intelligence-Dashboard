# Data quality, source and provenance policy

## Source approval

Each provider must have a registry entry and an explicit review status. Primary Malawi sources are preferred for national releases: Reserve Bank of Malawi (RBM), National Statistical Office (NSO) and Ministry of Finance. International sources such as the World Bank and IMF provide useful comparable series but do not replace national primary releases.

## Publication rules

1. Every displayed observation must expose source, indicator, unit, reference period and retrieval date.
2. Show publication/update dates only when supplied by the provider; never infer them from the observation year.
3. Missing values remain null and must not be plotted as zero.
4. Keep source frequency unchanged. Annual observations remain annual; do not interpolate or repeat them into daily/weekly values.
5. Any computed aggregation must be stored and labelled as derived, with its method documented.
6. Provisional, forecast or estimated status must be carried through to the user interface.
7. A changed value must create an observation revision record and be traceable to a new raw response hash.
8. Raw responses should be archived before parsing, with SHA-256 hashes and access controls.
9. Validate uniqueness, dates, numeric values, units, plausible ranges and unexpected changes before publishing.
10. A failed or stale source must be visible as stale/unavailable, not silently replaced by an unrelated source.

## World Bank connector limits

The initial connector uses the World Bank Indicators API v2 and annual indicators. API access does not mean every indicator is current or equally suitable. Review indicator metadata, methodology, source notes and reuse terms before production display. The connector is not a real-time feed.

## Data freshness

Freshness must be calculated relative to the source's known publication cadence and latest provider update. The system retrieval timestamp alone does not mean the underlying statistic is current.
