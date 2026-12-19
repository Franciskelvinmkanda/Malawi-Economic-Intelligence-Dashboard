# MEID reports workspace plan

## Purpose

The Reports area is the evidence and export workspace for Malawi Economic Intelligence Dashboard (MEID). It should help visitors discover what data is available, understand the limits of that data and export traceable records without implying that MEID has published a finished economic research report where it has not.

## Information architecture

1. **Reports overview** — counts of approved sources, tracked indicators, series and observations, with the current coverage period.
2. **Subject collections** — prices and inflation, trade and external sector, agriculture, currency and exchange rates, and national accounts. Collections are generated from the indicator catalogue and show their actual record counts.
3. **Dataset detail** — a future focused view for a selected indicator or series, with latest observation, historical chart, frequency, source, publication status, methodology and retrieval date.
4. **Data quality and coverage** — approved-source coverage, missing values, provisional observations, stale series, reporting-frequency gaps and known limitations.
5. **Exports** — CSV first, with PDF research briefs added only when a report has a defined narrative, methodology and reproducible figures.

## Interaction and export rules

- Subject cards filter the actual observation set. They must not invent or estimate missing values.
- CSV exports preserve the indicator code, value, unit, frequency, period, source name, observation status, source approval status, source URL and retrieval timestamp.
- Provisional observations remain visibly labelled as provisional.
- Source approval and observation publication status remain separate concepts.
- Empty subject collections explain that coverage is unavailable instead of displaying zero as an economic value.
- Date-range and indicator filters should be added to dataset detail before they are added globally to all report pages.

## Visual direction

Use the existing light analytical workspace: restrained violet accents, white surfaces, clear typographic hierarchy, compact evidence metadata and responsive cards. Avoid decorative charts without a meaningful series. Use motion only for subtle transitions and respect reduced-motion preferences.

## Current implementation scope

The first pass adds a reports overview, source and dataset coverage counts, selectable subject collections and scoped CSV export. It does not claim to generate narrative PDF reports. Those should be designed after the data-quality view and indicator-level report detail are specified.

## Next steps

1. Add indicator-level report detail with period filters and a source/methodology panel.
2. Add a dedicated data-quality view that distinguishes missing values, provisional records and source approval.
3. Design a repeatable PDF brief template with documented calculations and citations.
4. Validate each export against the underlying API records and test mobile layouts.
