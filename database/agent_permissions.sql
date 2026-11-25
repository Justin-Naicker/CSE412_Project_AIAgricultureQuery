DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'agricultural_agent'
    ) THEN
        CREATE ROLE agricultural_agent LOGIN;
    END IF;
END
$$;

GRANT CONNECT ON DATABASE agriculture_db
TO agricultural_agent;

GRANT USAGE ON SCHEMA public
TO agricultural_agent;

GRANT SELECT ON
    public.agricultural_data,
    public.country_agricultural,
    public.country_agricultural_data
TO agricultural_agent;

ALTER ROLE agricultural_agent
SET default_transaction_read_only = on;

ALTER ROLE agricultural_agent
SET statement_timeout = '10s';
