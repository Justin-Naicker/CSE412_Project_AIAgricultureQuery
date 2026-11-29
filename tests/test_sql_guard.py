import pytest

from codex_db.sql_guard import UnsafeSQL, validate_sql


@pytest.mark.parametrize(
    "query",
    [
        "SELECT country, product, value, unit FROM public.country_agricultural WHERE year=2020 ORDER BY value DESC LIMIT 5",
        "WITH grouped AS (SELECT country, SUM(value) AS total FROM country_agricultural GROUP BY country) SELECT * FROM grouped ORDER BY total DESC",
        "SELECT year, ROUND(AVG(value), 2) AS mean FROM country_agricultural GROUP BY year",
        "SELECT country, year, value-LAG(value) OVER (PARTITION BY country ORDER BY year) AS change FROM country_agricultural",
        "SELECT COUNT(*) FROM country_agricultural UNION ALL SELECT COUNT(*) FROM country_agricultural",
        "SELECT CAST(year AS VARCHAR), NULLIF(value,0), COALESCE(unit,'unknown') FROM country_agricultural",
        "SELECT CASE WHEN value>0 THEN value ELSE 0 END FROM country_agricultural WHERE (country='India' AND year BETWEEN 2019 AND 2020) OR country='Brazil'",
    ],
)
def test_allows_real_analysis_queries(query):
    assert validate_sql(query)


@pytest.mark.parametrize(
    "query",
    [
        "DELETE FROM country_agricultural",
        "UPDATE country_agricultural SET value=0",
        "SELECT * INTO stolen FROM country_agricultural",
        "SELECT * FROM country_agricultural FOR UPDATE",
        "SELECT * FROM country_agricultural; DELETE FROM country_agricultural",
        "WITH changed AS (DELETE FROM country_agricultural RETURNING *) SELECT * FROM changed",
        "WITH hidden AS (SELECT * FROM pg_catalog.pg_authid) SELECT * FROM country_agricultural",
        "WITH pg_class AS (SELECT * FROM pg_class) SELECT * FROM pg_class",
        "SELECT * FROM pg_catalog.country_agricultural",
        "SELECT * FROM faostat_s",
        "SELECT * FROM agricultural_data",
        "SELECT * FROM country_agricultural JOIN pg_catalog.pg_roles ON true",
        "SELECT pg_sleep(30) FROM country_agricultural",
        "SELECT set_config('statement_timeout','0',true) FROM country_agricultural",
        "SELECT pg_read_file('/etc/passwd') FROM country_agricultural",
        "SELECT dblink('db','query') FROM country_agricultural",
        "SELECT lo_import('/etc/passwd') FROM country_agricultural",
        "SELECT current_user FROM country_agricultural",
        "SELECT public.abs(value) FROM country_agricultural",
        "SELECT value::regclass FROM country_agricultural",
        "SELECT value OPERATOR(public.+) value FROM country_agricultural",
        "SELECT value OPERATOR(pg_catalog.+) value FROM country_agricultural",
        "SELECT country || country FROM country_agricultural",
        "SELECT REPLACE(country,'a','aaaa') FROM country_agricultural",
        "SELECT CAST(country AS CHAR(100000000)) FROM country_agricultural",
        "SELECT COUNT(pg_read_file('/etc/passwd')) FROM country_agricultural",
        "SELECT * FROM country_agricultural a, LATERAL (SELECT pg_sleep(3)) b",
        "WITH q AS (SELECT * FROM pg_catalog.pg_roles) SELECT (SELECT count(*) FROM q), country FROM country_agricultural",
        "SELECT * FROM generate_series(1,100000000)",
        "WITH RECURSIVE x AS (SELECT * FROM country_agricultural UNION ALL SELECT * FROM x) SELECT * FROM x",
        "SELECT 1",
        "COPY country_agricultural TO '/tmp/leak'",
        "EXPLAIN ANALYZE DELETE FROM country_agricultural",
    ],
)
def test_rejects_unsafe_or_out_of_scope_queries(query):
    with pytest.raises(UnsafeSQL):
        validate_sql(query)


def test_global_view_requires_explicit_scope():
    assert validate_sql("SELECT * FROM agricultural_data LIMIT 2", "agricultural_data")
    with pytest.raises(UnsafeSQL):
        validate_sql("SELECT * FROM country_agricultural", "agricultural_data")


def test_join_explosion_is_bounded_before_database_execution():
    query = "SELECT COUNT(*) FROM country_agricultural a " + " ".join(
        f"CROSS JOIN country_agricultural t{i}" for i in range(5)
    )
    with pytest.raises(UnsafeSQL, match="complexity"):
        validate_sql(query)


def test_cte_expansion_is_bounded_before_database_execution():
    ctes = ["q0 AS (SELECT * FROM country_agricultural)"]
    ctes += [f"q{i} AS (SELECT * FROM q{i - 1})" for i in range(1, 9)]
    with pytest.raises(UnsafeSQL, match="complexity"):
        validate_sql("WITH " + ", ".join(ctes) + " SELECT * FROM q8")


@pytest.mark.parametrize(
    "query", ["", "-- nothing", "SELECT ('unclosed", "x" * 20001, None]
)
def test_rejects_invalid_inputs(query):
    with pytest.raises(UnsafeSQL):
        validate_sql(query)
