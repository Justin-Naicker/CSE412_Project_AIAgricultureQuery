
SELECT country, product, year, value, unit
FROM country_agricultural_data
WHERE country = 'Kenya'
  AND product = 'Maize (corn)'
  AND measurement = 'Yield'
  AND year BETWEEN 2020 AND 2022
ORDER BY year;

SELECT country, value, unit
FROM country_agricultural_data
WHERE product = 'Wheat'
  AND measurement = 'Production'
  AND year = 2021
ORDER BY value DESC
LIMIT 10;

SELECT country, year, value, unit
FROM country_agricultural_data
WHERE product = 'Sugar cane'
  AND measurement = 'Yield'
  AND country IN ('India', 'Brazil')
  AND year BETWEEN 2020 AND 2022
ORDER BY year, country;

SELECT year, value, unit
FROM country_agricultural_data
WHERE product = 'Coffee, green'
  AND measurement = 'Yield'
  AND country = 'Brazil'
  AND year BETWEEN 2000 AND 2022
ORDER BY year;
