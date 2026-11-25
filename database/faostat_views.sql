CREATE OR REPLACE VIEW agricultural_data AS
SELECT
    area AS country,
    item AS product,
    element AS measurement,
    year::INT AS year,
    CASE
        WHEN element = 'Yield' AND unit = 'kg/ha'
        THEN value::NUMERIC / 1000
        ELSE value::NUMERIC
    END AS value,
    CASE
        WHEN element = 'Yield' AND unit = 'kg/ha'
        THEN 't/ha'
        ELSE unit
    END AS unit
FROM faostat_s
WHERE year ~ '^[0-9]{4}$' AND value ~ '^-?[0-9]+([.][0-9]+)?$';

CREATE OR REPLACE VIEW country_agricultural AS
SELECT agricultural_data.*
FROM agricultural_data JOIN country ON agricultural_data.country = country.country_name;