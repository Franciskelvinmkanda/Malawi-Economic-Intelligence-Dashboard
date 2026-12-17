INSERT INTO public.core_source
(name, institution, base_url, licence, terms_url, status, notes, created_at, updated_at)
VALUES
('World Bank Indicators API', 'World Bank', 'https://api.worldbank.org/v2',
 'Verify per dataset', 'https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets',
 'review', 'International comparison and historical context. Dataset-specific methodology and reuse terms require review before publication.',
 CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
ON CONFLICT (name) DO NOTHING;

INSERT INTO public.core_indicator (code, name, category, description, unit, methodology_url, active)
VALUES
('FP.CPI.TOTL.ZG', 'Inflation, consumer prices (annual %)', 'prices', 'Annual percentage change in consumer prices', '%', '', true),
('NY.GDP.MKTP.KD.ZG', 'GDP growth (annual %)', 'national_accounts', 'Annual percentage growth of GDP at market prices based on constant local currency', '%', '', true),
('PA.NUS.FCRF', 'Official exchange rate (LCU per US$, period average)', 'currency', 'Annual period-average official exchange rate', 'MWK per US$', '', true),
('NE.EXP.GNFS.CD', 'Exports of goods and services (current US$)', 'trade', 'Exports of goods and services in current US dollars', 'US$', '', true),
('NE.IMP.GNFS.CD', 'Imports of goods and services (current US$)', 'trade', 'Imports of goods and services in current US dollars', 'US$', '', true),
('NV.AGR.TOTL.ZS', 'Agriculture, forestry, and fishing, value added (% of GDP)', 'agriculture', 'Agriculture value added as a percentage of GDP', '% of GDP', '', true)
ON CONFLICT (code) DO NOTHING;

INSERT INTO public.core_series
(indicator_id, source_id, country_code, frequency, seasonal_adjustment, source_series_code)
SELECT i.id, s.id, 'MWI', 'A', '', i.code
FROM public.core_indicator i
JOIN public.core_source s ON s.name = 'World Bank Indicators API'
WHERE i.code IN (
 'FP.CPI.TOTL.ZG','NY.GDP.MKTP.KD.ZG','PA.NUS.FCRF',
 'NE.EXP.GNFS.CD','NE.IMP.GNFS.CD','NV.AGR.TOTL.ZS'
)
ON CONFLICT (indicator_id, source_id, country_code, frequency, seasonal_adjustment) DO NOTHING;
