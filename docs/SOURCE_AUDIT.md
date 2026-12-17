# Malawi economic data source audit

Audit date: 17 December 2026. An official publisher is not automatically a documented API or a redistribution licence.

## Reserve Bank of Malawi

| Dataset | Official entry point | Observed frequency | Access | Status |
|---|---|---|---|---|
| Official foreign exchange rates | https://www.rbm.mw/Statistics/MajorRates/Home/ | Daily | Dated HTML table with buying, middle and selling | Publisher verified; parser implemented; monitor layout |
| Daily foreign exchange bureaux rates | https://www.rbm.mw/FinancialMarkets/DailyForeignBureauxRates/ | Daily dated documents | Downloadable documents | Separate bureau market series, not the official central-bank rate |
| Monthly exchange-rate statistics | https://www.rbm.mw/Statistics/FinancialData | Monthly files | Downloadable publications | Publisher verified; parser pending |
| Inflation | https://www.rbm.mw/Statistics/InflationRates/ | Monthly | Web publication / documents | Publisher verified; connector pending |
| Monetary survey and monetary authorities | https://www.rbm.mw/Statistics/FinancialData | Monthly | Downloadable files | Publisher verified; connector pending |

RBM official rates are MWK per unit of foreign currency. Buying, middle and selling are separate series. The publication date is parsed from the heading. The inspected page supplies no publication timestamp, so MEID leaves that field null and records retrieval time separately. IMF metadata independently describes RBM selected official rates as disseminated daily and states the preceding-day market-rate averaging methodology: https://dsbb.imf.org/egdds/dqaf-base/country/MWI/category/EXR00

## National Statistical Office

| Dataset | Official entry point | Frequency | Status |
|---|---|---|---|
| CPI and price statistics | https://nsomalawi.mw/report-type/consumer-price-index/ | Monthly; official report archive | Publisher verified; NSO monthly headline/food/non-food YoY connector implemented; reuse terms under review |
| International merchandise trade statistics | https://nsomalawi.mw/report-type/trade-balance/ | Monthly | Official report connector live-verified; monthly exports, imports and trade balance; provisional values; USD and MWK workbooks available |
| GDP / national accounts | https://www.nsomalawi.mw/ | Quarterly or annual by series | Verify each dataset's actual frequency |
| Agriculture statistics | https://www.nsomalawi.mw/ | Survey / periodic | Verify coverage and frequency |

## Ministry of Finance

| Dataset | Official entry point | Frequency | Status |
|---|---|---|---|
| Budget and fiscal reports | https://www.finance.gov.mw/ | Annual budget cycle and periodic reports | Individual files and definitions need verification |
| Public debt | https://www.finance.gov.mw/ | Periodic | Reporting periods and machine-readable coverage need verification |

## Live validation result

On 17 December 2026 the official page returned a publication date of 17 December 2026 and 38 currency rows. The live connector parsed all 38 rows and inserted 114 daily observations into MEID Supabase: buying, middle and selling for each currency. The first live run's quality check passed. The USD table values were buying 1717.0236, middle 1734.0118 and selling 1751.0000 MWK per USD. The publication timestamp remains unknown and is not inferred.

## Feed selection and safeguards

Use the RBM Major Rates page as the source of record. Do not use third-party republishers as the authoritative source. Do not combine central-bank official rates with commercial-bank, bureau or market quotes. A fallback source must have its own source and series. Review RBM reuse/redistribution terms before public redistribution.


The NSO CPI source audit and initial connector design are documented in `docs/NSO_CPI_SOURCE_AUDIT.md`. The latest report inspected is November 2026, issued 15 December 2026. Its reported headline year-on-year inflation is 18.1%, food 12.9%, non-food 27.1%, national month-on-month inflation 1.8%, and CPI index 312.2 (December 2021=100). These are source-published figures, not inferred or forecast values.

The NSO October 2026 International Merchandise Trade Statistics report publishes a monthly series from October 2025 to October 2026. It reports October exports of US$149.0 million, imports of US$387.9 million and trade balance of -US$238.9 million. Values are provisional; exports are FOB and imports are CIF. NSO states the underlying formal customs records are supplied by the Malawi Revenue Authority. This is a verified candidate for the next connector, not yet ingested.

The NSO trade connector is merged and live-verified. It loaded 13 monthly periods (October 2025–October 2026) across exports, imports and trade balance: 39 observations. October 2026 values stored in Supabase are exports US$149.0m, imports US$387.9m and balance -US$238.9m, all marked provisional. One passing data-quality check confirms the reported figures reconcile within rounding tolerance.

## Reuse and redistribution terms review

This review distinguishes permission to access public information from permission to republish source material or redistribute datasets. The database source registry therefore remains `review` until the relevant dataset-level conditions are confirmed.

### World Bank Indicators API

The World Bank's current dataset terms state that World Bank-produced datasets are generally made available under CC BY 4.0 unless a dataset is labelled otherwise. The terms permit API use to facilitate access through another website or software application, subject to attribution and other conditions. However, the terms explicitly warn that some indicators contain third-party data and may have separate restrictions or require consent from the original provider.

References:
- https://www.worldbank.org/ext/en/legal/terms-conditions/datasets
- https://datacatalog.worldbank.org/public-licenses
- https://datacatalog.worldbank.org/faq

MEID action: do not automatically assign CC BY 4.0 to every World Bank API series. Verify the source/metadata for each of the six selected WDI indicators, retain attribution and link to the applicable terms. The World Bank source remains under review until this indicator-level check is documented.

### National Statistical Office

The Malawi National Data Archive's terms distinguish open data, public-use files and licensed files. They restrict redistribution of non-open datasets without written NSO permission. That policy concerns the archive's studies and microdata; it should not be assumed to be the licence for aggregate CPI and trade bulletins. The public CPI and trade report pages inspected do not, by themselves, establish an explicit open-data licence for republication in MEID.

References:
- https://demo2.gov.mw/mnada/index.php/terms-of-use
- https://nsomalawi.mw/report-type/consumer-price-index/
- https://nsomalawi.mw/report-type/trade-balance/

MEID action: keep both NSO sources under review. Request written clarification from NSO on republication of the aggregate monthly statistics, derived charts, archived report files and API access. Continue internal ingestion and validation, but do not expose downloadable source files or imply an open licence until confirmed.

### Reserve Bank of Malawi

The RBM Access to Information Manual says information seekers should use information according to the justification in their request and, where used in a document, provide the information holder a copy within five working days of publication. It also states that reproduction fees may apply. This is an access-to-information framework, not an explicit blanket licence for automated scraping or unrestricted online redistribution.

References:
- https://www.rbm.mw/Content/ati/Reserve%20Bank%20of%20Malawi%20Access%20to%20Information%20Manual.pdf
- https://www.rbm.mw/Content/ati/ACCESS%20TO%20INFORMATION%20ACT%2C%202017.pdf

MEID action: keep RBM under review and request written clarification on republication of the daily exchange-rate table, historical storage, charts and automated API-style access. The fact that the table is publicly viewable does not, by itself, settle redistribution rights.

## Current decision

All four sources remain under review in the live registry. This is intentional and prevents the read-only public API from exposing data before the relevant reuse conditions are confirmed. The dashboard can be developed against a controlled development environment, but a public release must preserve this source-approval gate.
