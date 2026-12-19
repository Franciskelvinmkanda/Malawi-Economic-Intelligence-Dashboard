# MEID source reuse and publication review

Review date: 19 December 2026  
Scope: the four source records registered in the MEID Neon `meid` database. This is a documented source review, not a legal opinion. The review covers published aggregate indicators currently ingested by MEID; it does not grant rights to source documents, logos, microdata or underlying administrative records.

## Decisions recorded in the source registry

| Source | Registry status | Reuse basis | Scope and conditions |
|---|---|---|---|
| World Bank Indicators API | `approved` | CC BY 4.0 is displayed on each of the six current indicator pages checked individually. | Attribution, link to dataset terms, no endorsement, and recheck metadata for every new indicator. |
| NSO Consumer Price Index | `approved` | Malawi Statistical Quality Assurance Framework (MSQAF, April 2023), Requirement 17.1 says published statistics are open for free use and re-dissemination provided the responsible agency is referenced. | Published aggregate CPI statistics only. Attribute NSO and link the exact release. |
| NSO International Merchandise Trade Statistics | `approved` | Same MSQAF Requirement 17.1. | Published aggregate NSO trade statistics only. Does not authorize reuse of underlying Malawi Revenue Authority customs records or microdata. Preserve provisional status and FOB/CIF methodology. |
| Reserve Bank of Malawi Daily Exchange Rates | `review` | The rate page footer states “Copyright 2026 Reserve Bank of Malawi. All Rights Reserved.” No explicit open-data reuse licence was located. | Do not systematically republish through MEID until RBM confirms permission or a licence. |

The three approved records were updated in the Neon `main` branch source registry on 19 December 2026. RBM remains under review. No observations or ingestion records were changed.

## World Bank indicator-by-indicator check

All six indicators currently stored under the World Bank source were checked against their individual Data pages. Each page displays `CC BY-4.0`.

| Indicator code | Indicator | Data page |
|---|---|---|
| `FP.CPI.TOTL.ZG` | Inflation, consumer prices (annual %) | https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG |
| `NE.EXP.GNFS.CD` | Exports of goods and services (current US$) | https://data.worldbank.org/indicator/NE.EXP.GNFS.CD |
| `NE.IMP.GNFS.CD` | Imports of goods and services (current US$) | https://data.worldbank.org/indicator/NE.IMP.GNFS.CD |
| `NV.AGR.TOTL.ZS` | Agriculture, forestry, and fishing, value added (% of GDP) | https://data.worldbank.org/indicator/NV.AGR.TOTL.ZS |
| `NY.GDP.MKTP.KD.ZG` | GDP growth (annual %) | https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG |
| `PA.NUS.FCRF` | Official exchange rate (LCU per US$, period average) | https://data.worldbank.org/indicator/PA.NUS.FCRF |

Important qualifications:

- The inflation indicator page identifies the IMF International Financial Statistics database as its source.
- The official exchange-rate indicator page also identifies IMF International Financial Statistics.
- CC BY 4.0 is displayed on those indicator pages. Attribute both the World Bank dataset and the named original source where applicable.
- World Bank dataset terms warn that some third-party datasets or indicators may have different conditions. The approval is limited to these six individually checked indicators, not every series available through the API.
- The World Bank must not be represented as endorsing MEID. Do not use its logo or branding to imply affiliation.
- Include the dataset terms URL when facilitating access or redistributing data: https://www.worldbank.org/ext/en/legal/terms-conditions/datasets

## NSO basis and conditions

The official Malawi Statistical Quality Assurance Framework, published by the National Statistical Office in April 2023, states under Requirement 17.1 that published statistics are open for free use and re-dissemination provided the responsible agency is referenced.

Source document:
https://cms.nsomalawi.mw/api/download/410/Malawi-Statistical-Quality-Assurance-Framework_April-2023_FINAL.pdf

The National Statistics Act 2013 describes the NSO's functions for collecting, compiling, analysing, publishing and disseminating statistical information. The reuse decision recorded here is based on the NSO's published MSQAF statement, not an assumption that every item hosted on the NSO website is unrestricted.

For both NSO sources:

- Credit the National Statistical Office of Malawi (NSO).
- Link to the exact original monthly release used for each observation.
- Preserve publication dates, units, period definitions and methodological notes.
- Do not republish microdata, confidential respondent information, source report artwork or third-party materials under this approval.
- Trade approval applies only to the published aggregate NSO trade statistics. It does not extend to underlying customs records supplied by the Malawi Revenue Authority.
- NSO trade observations remain marked provisional until the publisher revises or confirms them. Source approval does not change observation status.

## RBM decision

The official RBM exchange-rate page provides public access to daily rates but its footer states “Copyright 2026 Reserve Bank of Malawi. All Rights Reserved.” The page did not expose a separate open-data licence or explicit permission to scrape and systematically redistribute the table.

Public access is not treated as a republication licence. The RBM source remains `review`. Before changing it to approved, request written confirmation covering:

1. Automated retrieval of the daily buying, middle and selling rates.
2. Republishing the rates in MEID, including historical values.
3. Commercial or public-facing use, if MEID may later be monetised.
4. Required attribution, source links, update frequency and any disclaimer.
5. Whether caching, archiving and derived charts are permitted.

RBM source page:
https://www.rbm.mw/Statistics/MajorRates/Home/

RBM contact information is available at:
https://www.rbm.mw/

## Required attribution presentation

Use clear attribution on the dashboard and in exported CSV files:

- NSO: `Source: National Statistical Office of Malawi (NSO). [Original release link].`
- World Bank: `Source: World Bank, World Development Indicators. [Indicator code and original source where named]. Licensed under CC BY 4.0. [Dataset terms link].`
- RBM: do not publish its observations externally until written reuse permission is obtained.

CSV exports should include source name, source URL, indicator code, period, retrieval timestamp, observation status, source approval status and the relevant licence/attribution field. Do not imply World Bank, NSO or RBM endorsement.

## Operational follow-up

1. Keep the source registry approved only for the three scoped sources above.
2. Keep RBM under review until written permission is received.
3. Keep the approved World Bank list constrained to the six reviewed indicator codes; review each additional indicator's own licence metadata.
4. Keep NSO approvals limited to published aggregate statistics.
5. Keep source approval separate from observation status. In particular, NSO trade observations remain provisional.
6. Keep the approved-only API publication gate. Never restore an unauthenticated `include_review=true` bypass.
7. Recheck publisher terms when sources change their policies and record the review date.

## Primary references

- Malawi Statistical Quality Assurance Framework, Requirement 17.1: https://cms.nsomalawi.mw/api/download/410/Malawi-Statistical-Quality-Assurance-Framework_April-2023_FINAL.pdf
- National Statistics Act 2013: https://nsomalawi.mw/publication/national-statistics-act-2013-2/
- World Bank Terms of Use for Datasets: https://www.worldbank.org/ext/en/legal/terms-conditions/datasets
- World Bank Data Access and Licensing: https://datacatalog.worldbank.org/public-licenses
- RBM Daily Exchange Rates page: https://www.rbm.mw/Statistics/MajorRates/Home/

This review reflects the publisher terms and indicator pages inspected on 19 December 2026. Publisher terms can change. Recheck them before expanding the source scope or adding new datasets.
