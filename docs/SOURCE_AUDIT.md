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

A publisher's public website is not automatically a reuse licence. The review checked the controlling source policy and, for World Bank data, each current indicator page. The resulting source-level decisions were recorded in the Neon `main` source registry on 19 December 2026.

| Source | Current registry status | Decision basis |
|---|---|---|
| World Bank Indicators API | `approved` | CC BY 4.0 displayed on each of the six MEID indicator pages checked individually. |
| NSO CPI | `approved` | Malawi Statistical Quality Assurance Framework (April 2023), Requirement 17.1: published statistics are open for free use and re-dissemination with attribution. |
| NSO international merchandise trade | `approved` | Same NSO policy, scoped to published aggregate statistics only. The approval does not extend to underlying Malawi Revenue Authority customs records or microdata. |
| RBM daily exchange rates | `approved` | MEID project owner confirmed permission received from RBM to redisplay the daily exchange-rate data. Approval is limited to the scope and conditions in the original RBM correspondence. |

### World Bank Indicators API

The six current indicator pages all display CC BY 4.0:

- FP.CPI.TOTL.ZG — https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG
- NE.EXP.GNFS.CD — https://data.worldbank.org/indicator/NE.EXP.GNFS.CD
- NE.IMP.GNFS.CD — https://data.worldbank.org/indicator/NE.IMP.GNFS.CD
- NV.AGR.TOTL.ZS — https://data.worldbank.org/indicator/NV.AGR.TOTL.ZS
- NY.GDP.MKTP.KD.ZG — https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG
- PA.NUS.FCRF — https://data.worldbank.org/indicator/PA.NUS.FCRF

The inflation and official exchange-rate pages identify IMF International Financial Statistics as the original source. Attribute World Bank, World Development Indicators and identify IMF where applicable. World Bank dataset terms allow API use to facilitate access through other applications, subject to attribution and conditions, but warn that some third-party datasets can have exceptions. Approval therefore applies only to these six checked indicators. Review each additional indicator's metadata before ingestion or publication.

References:
- https://www.worldbank.org/ext/en/legal/terms-conditions/datasets
- https://datacatalog.worldbank.org/public-licenses
- https://datacatalog.worldbank.org/faq

### National Statistical Office

The Malawi Statistical Quality Assurance Framework, published by NSO in April 2023, states under Requirement 17.1 that published statistics are open for free use and re-dissemination provided the responsible agency is referenced.

Reference:
- https://cms.nsomalawi.mw/api/download/410/Malawi-Statistical-Quality-Assurance-Framework_April-2023_FINAL.pdf

The approvals are limited to the published aggregate CPI and merchandise trade statistics. Attribute NSO and link to the exact monthly release. They do not grant rights to microdata, report artwork, logos, unrelated third-party material or underlying MRA customs records. NSO trade observations remain marked provisional; source approval does not change their observation status.

The National Statistics Act 2013 describes NSO's functions for publishing and disseminating statistical information:
- https://nsomalawi.mw/publication/national-statistics-act-2013-2/

### Reserve Bank of Malawi

The RBM daily exchange-rate page displays a footer stating Copyright 2026 Reserve Bank of Malawi. All Rights Reserved. The page does not expose an explicit open-data licence for systematic automated republication.

References:
- https://www.rbm.mw/Statistics/MajorRates/Home/
- https://www.rbm.mw/Content/ati/Reserve%20Bank%20of%20Malawi%20Access%20to%20Information%20Manual.pdf
- https://www.rbm.mw/Content/ati/ACCESS%20TO%20INFORMATION%20ACT%2C%202017.pdf

RBM daily exchange-rate data is approved for redisplay based on permission confirmed by the MEID project owner. Preserve the original RBM correspondence and follow its conditions. Do not extend approval to other RBM datasets without separate review. Public accessibility alone is not treated as permission to republish.

See [the detailed source reuse review](SOURCE_REUSE_REVIEW_2026-12-19.md) for the full decision record, attribution guidance and operational conditions.
