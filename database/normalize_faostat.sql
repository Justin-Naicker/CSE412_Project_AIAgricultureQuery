-- Actual QCL dimensions and facts, separate from the historical public demo.
-- Run only through scripts/normalize_faostat.py in a new project database.
CREATE SCHEMA IF NOT EXISTS faostat;

CREATE TABLE IF NOT EXISTS faostat.region (
    region_code text PRIMARY KEY,
    region_name text NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS faostat.country (
    country_code text PRIMARY KEY,
    country_name text NOT NULL,
    area_m49 text NOT NULL,
    is_aggregate boolean NOT NULL,
    canonical_reporting boolean NOT NULL,
    hemisphere text NOT NULL DEFAULT 'Unknown'
        CHECK (hemisphere IN ('Northern', 'Southern', 'Both', 'Unknown')),
    region_code text REFERENCES faostat.region(region_code),
    geometry_iso3 text,
    min_lat numeric,
    max_lat numeric,
    classification_note text NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS faostat.country_region (
    country_code text PRIMARY KEY REFERENCES faostat.country(country_code),
    region_code text NOT NULL REFERENCES faostat.region(region_code)
);

CREATE TABLE IF NOT EXISTS faostat.item (
    item_code text PRIMARY KEY,
    item_name text NOT NULL,
    item_code_cpc text NOT NULL,
    item_type text NOT NULL CHECK (item_type IN ('Crop', 'Livestock', 'Aggregate', 'Product')),
    is_aggregate boolean NOT NULL
);

CREATE TABLE IF NOT EXISTS faostat.crop (
    item_code text PRIMARY KEY REFERENCES faostat.item(item_code),
    crop_group text NOT NULL
);

CREATE TABLE IF NOT EXISTS faostat.livestock (
    item_code text PRIMARY KEY REFERENCES faostat.item(item_code),
    livestock_group text NOT NULL
);

CREATE TABLE IF NOT EXISTS faostat.element (
    element_code text PRIMARY KEY,
    element_name text NOT NULL,
    source_unit text NOT NULL,
    unit text NOT NULL
);

CREATE TABLE IF NOT EXISTS faostat.observation (
    obs_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    country_code text NOT NULL REFERENCES faostat.country(country_code),
    item_code text NOT NULL REFERENCES faostat.item(item_code),
    element_code text NOT NULL REFERENCES faostat.element(element_code),
    year integer NOT NULL,
    value numeric,
    source_value text,
    source_year_code text NOT NULL,
    source_flag text,
    source_note text,
    UNIQUE (country_code, item_code, element_code, year)
);

CREATE TABLE IF NOT EXISTS faostat.import_manifest (
    dataset_id text PRIMARY KEY CHECK (dataset_id = 'team-qcl-snapshot'),
    source_rows bigint NOT NULL,
    geography_sha256 char(64) NOT NULL,
    geography_provenance jsonb NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- This is one reporting-area policy, not a sovereignty classification.
-- The reviewed registry excludes composite/overlapping and historical areas.
-- Missing source observations stay in the normalized fact table as NULL values.
CREATE OR REPLACE VIEW public.normalized_agricultural AS
SELECT c.country_name AS country, i.item_name AS product,
       e.element_name AS measurement, o.year, o.value, e.unit,
       c.country_code, i.item_code, e.element_code, i.item_type,
       c.hemisphere, COALESCE(r.region_name, 'Unknown') AS region, o.source_flag
FROM faostat.observation o
JOIN faostat.country c ON c.country_code = o.country_code
JOIN faostat.item i ON i.item_code = o.item_code
JOIN faostat.element e ON e.element_code = o.element_code
LEFT JOIN faostat.region r ON r.region_code = c.region_code
WHERE c.canonical_reporting AND o.value IS NOT NULL;

COMMENT ON VIEW public.normalized_agricultural IS
'Real FAOSTAT QCL facts joined to normalized dimensions. Reviewed, non-overlapping current reporting areas only; not a sovereignty registry. China mainland is separate and composite China excluded. Geographic regions are single UN M49 macroregions. Both denotes a reporting area crossing the equator, never a split of national production. Only kg/ha Yield converts to t/ha; all other source units retained. Missing values excluded from this view but preserved in faostat.observation. Historical public Phase2 seed tables are untouched.';

CREATE INDEX IF NOT EXISTS observation_product_element_year
    ON faostat.observation (item_code, element_code, year)
    INCLUDE (country_code, value) WHERE value IS NOT NULL;
