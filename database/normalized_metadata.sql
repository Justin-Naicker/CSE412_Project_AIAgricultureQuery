-- Installation-time catalogue for the immutable, reviewed global snapshot.
-- Run as the database owner through normalize_faostat.py or refresh_metadata.py.
-- Refresh after an administrator deliberately changes the underlying data.
CREATE MATERIALIZED VIEW IF NOT EXISTS public.normalized_agricultural_metadata AS
SELECT country, product, measurement, unit, MIN(year) AS first_year,
       MAX(year) AS last_year, COUNT(*) AS records,
       GROUPING(country, product, measurement, unit) AS grouping
FROM public.normalized_agricultural
GROUP BY GROUPING SETS ((country), (product), (measurement), (unit), ())
WITH NO DATA;

REFRESH MATERIALIZED VIEW public.normalized_agricultural_metadata;
ANALYZE public.normalized_agricultural_metadata;

COMMENT ON MATERIALIZED VIEW public.normalized_agricultural_metadata IS
'Exact label counts and year bounds for normalized_agricultural at installation/refresh time. Built from canonical, nonmissing global observations only. Refresh through scripts/refresh_metadata.py after administrative data changes. No raw observations or credentials.';
