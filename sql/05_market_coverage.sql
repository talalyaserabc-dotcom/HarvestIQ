-- Count candidate matches after corrections and date parsing. This is not a pricing rule.
-- Count price keys before joining, keep missing and ambiguous cases, never substitute a price.
CREATE OR REPLACE TABLE market_coverage AS
WITH tx AS (
    SELECT row_id, txn_date AS d, lower(nullif(trim(market),'')) AS m,
           lower(nullif(trim(variety),'')) AS v, lower(nullif(trim(grade),'')) AS g
    FROM clean_sales
), pk AS (
    SELECT "date"::DATE AS d, lower(nullif(trim(market_key),'')) AS m,
           lower(nullif(trim(variety),'')) AS v, lower(nullif(trim(grade),'')) AS g, modal_per_kg
    FROM prices
), by_day AS (
    SELECT d,m,count(*) AS day_matches FROM pk GROUP BY d,m
), by_variety AS (
    SELECT d,m,v,count(*) AS variety_matches, count(*) FILTER (WHERE modal_per_kg>0) AS positive_prices
    FROM pk GROUP BY d,m,v
), by_grade AS (
    SELECT d,m,v,g,count(*) AS grade_matches FROM pk GROUP BY d,m,v,g
), arrivals_day AS (
    SELECT "date"::DATE AS d, lower(nullif(trim(market_key),'')) AS m, count(*) AS arrival_matches
    FROM arrivals GROUP BY 1,2
)
SELECT tx.row_id, coalesce(day_matches,0) AS day_matches, coalesce(variety_matches,0) AS variety_matches,
       coalesce(grade_matches,0) AS grade_matches, coalesce(arrival_matches,0) AS arrival_matches,
       coalesce(positive_prices,0) AS positive_prices
FROM tx LEFT JOIN by_day USING(d,m)
        LEFT JOIN by_variety USING(d,m,v)
        LEFT JOIN by_grade USING(d,m,v,g)
        LEFT JOIN arrivals_day USING(d,m);
