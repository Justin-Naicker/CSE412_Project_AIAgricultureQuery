-- Real, precomputed satellite-derived land-cover areas. No synthetic fallback.
-- The importer runs this file inside its own transaction in a NEW project DB.
CREATE TABLE IF NOT EXISTS public.satellite_dataset (
    dataset_id text PRIMARY KEY,
    title text NOT NULL,
    source_url text NOT NULL,
    source_sha256 char(64) NOT NULL,
    snapshot_sha256 char(64) NOT NULL,
    provenance jsonb NOT NULL
);

CREATE TABLE IF NOT EXISTS public.satellite_observation (
    dataset_id text NOT NULL REFERENCES public.satellite_dataset(dataset_id),
    area_code text NOT NULL,
    area_m49 text NOT NULL,
    country text NOT NULL,
    item_code text NOT NULL CHECK (item_code = '6971'),
    product text NOT NULL CHECK (product = 'Herbaceous crops'),
    element_code text NOT NULL CHECK (element_code = '5013'),
    measurement text NOT NULL CHECK (measurement = 'Area from WorldCover'),
    year integer NOT NULL CHECK (year = 2021),
    source_unit text NOT NULL CHECK (source_unit = '1000 ha'),
    source_value numeric NOT NULL CHECK (source_value >= 0),
    source_flag text NOT NULL CHECK (source_flag = 'E'),
    PRIMARY KEY (dataset_id, area_code, item_code, element_code, year)
);

CREATE OR REPLACE VIEW public.satellite_agricultural AS
SELECT country, product, measurement, year,
       source_value * 1000 AS value, 'ha'::text AS unit
FROM public.satellite_observation;

COMMENT ON VIEW public.satellite_agricultural IS
'FAOSTAT LC national herbaceous-crop land-cover areas derived from ESA WorldCover 2021 v200 (Sentinel-1/2). Eight selected reporting entities. Estimated areas, not crop-specific harvested area, production, or yield. Source unit 1000 ha converted to ha; source flags and provenance retained in satellite_observation/satellite_dataset. China is FAOSTAT combined reporting entity 351.';
