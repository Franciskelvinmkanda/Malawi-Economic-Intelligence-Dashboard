# NSO Consumer Price Index source audit

Audit date: 17 December 2026.

## Selected primary source

- Publisher: National Statistical Office of Malawi.
- Official report archive: https://nsomalawi.mw/report-type/consumer-price-index/
- Latest report inspected: https://nsomalawi.mw/statistical-report/consumer-price-indices-cpi-november-2026/
- Latest publication inspected: November 2026 CPI report, issued 15 December 2026.
- Source frequency: monthly.
- Report content includes year-on-year headline, food and non-food inflation history, monthly CPI and month-on-month inflation.
- Release calendar lists CPI as a regular monthly release, with the next publication scheduled for 15 January 2027.
- Reuse/redistribution terms remain under review. Publisher and publication identity are verified; no machine-readable API contract has been established.

## Initial MEID series

| Series code | Definition | Unit | Frequency |
|---|---|---|---|
| NSO:CPI:HEADLINE_YOY | Headline CPI inflation, year-on-year | % | Monthly |
| NSO:CPI:FOOD_YOY | Food CPI inflation, year-on-year | % | Monthly |
| NSO:CPI:NONFOOD_YOY | Non-food CPI inflation, year-on-year | % | Monthly |

The connector reads the official NSO CPI report archive, selects the latest dated report link hosted on nsomalawi.mw, and parses the monthly history table. It archives the raw report HTML and hashes it before persistence.

The publication timestamp is not inferred. The report's month is the observation period, not its publication date. Source publication timestamp remains null unless the publisher exposes a machine-readable timestamp in a future connector revision.

## November 2026 source values

The official November 2026 report states:
- Headline year-on-year inflation: 18.1%.
- Food year-on-year inflation: 12.9%.
- Non-food year-on-year inflation: 27.1%.
- Month-on-month national inflation: 1.8%.

The November 2026 CPI index is 312.2 (December 2021 = 100). The initial connector deliberately ingests the three historical year-on-year series only. CPI index and month-on-month series can be added after a separate parser and validation review.

## Limitations and safeguards

- The connector depends on the public report archive and HTML table layout, not a documented API.
- It is tested against representative official report table markup. The first live run must be inspected before treating the connector as operational.
- No third-party data republisher is used.
- The NSO source remains under review pending reuse/redistribution terms.
- The report archive may expose only a limited rolling history in each release; the connector preserves all periods present in each fetched report and records revisions.
