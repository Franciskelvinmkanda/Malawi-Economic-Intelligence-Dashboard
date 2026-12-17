# NSO International Merchandise Trade source audit

Audit date: 17 December 2026.

## Selected primary source

- Publisher: National Statistical Office of Malawi.
- Official report archive: https://nsomalawi.mw/report-type/trade-balance/
- Latest report inspected: https://nsomalawi.mw/statistical-report/malawi-international-merchandise-trade-statistics-october-2026/
- Observation period: October 2026; report issued 15 November 2026.
- Source frequency: monthly.
- Latest report includes monthly exports, imports and trade balance from October 2025 through October 2026.
- Status: provisional; revisions may be published.
- Methodology: exports valued FOB; imports valued CIF. NSO states formal customs records are supplied by the Malawi Revenue Authority.
- Official report provides USD and MWK Excel workbooks; initial MEID connector uses the USD million table in the report.

## Initial MEID series

| Series code | Definition | Unit | Frequency |
|---|---|---|---|
| NSO:TRADE:EXPORTS_USD | Merchandise exports, FOB | US$ million | Monthly |
| NSO:TRADE:IMPORTS_USD | Merchandise imports, CIF | US$ million | Monthly |
| NSO:TRADE:BALANCE_USD | Exports minus imports | US$ million | Monthly |

Negative trade balance values represent a deficit. The connector preserves provisional status on every observation. It validates that exports minus imports reconciles to the published trade balance within rounding tolerance.

## October 2026 source values

- Exports: US$149.0 million.
- Imports: US$387.9 million.
- Trade balance: -US$238.9 million.
- Report states the figures are provisional.

## Limitations and safeguards

- Connector depends on NSO's public HTML archive and report layout, not a documented API.
- It does not derive MWK values by applying an exchange rate to USD figures.
- It does not infer a publication timestamp; retrieval time is recorded separately.
- Source remains under review pending reuse/redistribution terms.
- Live validation completed on 17 December 2026. The official archive selected the October 2026 report; 13 monthly periods × 3 series = 39 observations were inserted into Supabase. October 2026 values were verified as exports US$149.0m, imports US$387.9m and trade balance -US$238.9m, all marked provisional. The quality check passed.
