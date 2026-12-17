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
| CPI and price statistics | https://www.nsomalawi.mw/ | Monthly publications where issued | Publisher identified; dataset-specific file/API, historical coverage and reuse terms need verification |
| Trade statistics | https://www.nsomalawi.mw/ | Periodic | Publication calendar and formats need verification |
| GDP / national accounts | https://www.nsomalawi.mw/ | Quarterly or annual by series | Verify each dataset's actual frequency |
| Agriculture statistics | https://www.nsomalawi.mw/ | Survey / periodic | Verify coverage and frequency |

## Ministry of Finance

| Dataset | Official entry point | Frequency | Status |
|---|---|---|---|
| Budget and fiscal reports | https://www.finance.gov.mw/ | Annual budget cycle and periodic reports | Individual files and definitions need verification |
| Public debt | https://www.finance.gov.mw/ | Periodic | Reporting periods and machine-readable coverage need verification |

## Feed selection and safeguards

Use the RBM Major Rates page as the source of record. Do not use third-party republishers as the authoritative source. Do not combine central-bank official rates with commercial-bank, bureau or market quotes. A fallback source must have its own source and series. Review RBM reuse/redistribution terms before public redistribution.
