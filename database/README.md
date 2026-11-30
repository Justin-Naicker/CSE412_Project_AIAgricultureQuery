# Agricultural Database

This application serves as an agricultural application that allows users to query for agricultural data. We utilize PostgreSQL and agricultural data from the FAOSTAT Crops dataset. We use natural language processing and questions to retrieve and compare agriculture data.

## Database

For the complete current application, use [full database setup](../docs/DATABASE_UPGRADE.md).
It preserves the original dump and public demo schema, populates actual normalized
QCL relations in a fresh database, and imports the small real satellite snapshot.
The remaining baseline instructions describe the original public schema.

The database contains nine tables:

- country
- country_region
- crop
- element
- item
- livestock
- observation
- region
- satellite_result

## Application Views

- agricultural_data: All FAOSTAT records (including geographic) 
- country_agricultural: Records for the our six original countries
- country_agricultural_data: View for our six original countries
- faostat_observations: Observation Records
- faostat_country_observations: Records for our six original countries

## Prerequisites

- PostgreSQL
- PostgreSQL admin account

## Option 1: Restore Database Dump

Run from the root:

createdb -U postgres agriculture_db

pg_restore -U postgres -d agriculture_db --no-owner --no-privileges --exit-on-error --single-transaction database/agriculture_db.dump

## Option 2: Manual Setup

Create an empty database and execute the setup script:

createdb -U postgres agriculture_db

psql -U postgres -d agriculture_db -v ON_ERROR_STOP=1 --single-transaction -f database/setup.sql

Download the FAOSTAT Crops and Livestock Products dataset:

https://www.fao.org/faostat/en/#data/QCL

Connect to PostgreSQL:

psql -U postgres -d agriculture_db

Import CSV

\copy public.faostat_s FROM 'C:/FAOSTAT/data/Production_Crops_Livestock_E_All_Data_(Normalized).csv' CSV HEADER

## Agent

psql -U postgres -d agriculture_db -v ON_ERROR_STOP=1 --single-transaction -f database/agent_permissions.sql

psql -U postgres -d agriculture_db

\password agricultural_agent


The agricultural_agent role has:

- SELECT access
- Read-only transactions

## Verification

Connect to agriculture_db and run:

SELECT COUNT(*) FROM faostat_s;
SELECT COUNT(*) FROM agricultural_data;
SELECT COUNT(*) FROM country_agricultural;

Expected results:

- 4209110
- 4114755
- 150781
