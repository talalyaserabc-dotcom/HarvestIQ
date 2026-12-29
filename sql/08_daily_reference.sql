-- Reduce public prices to one candidate record per date, mapped market and variety.
-- Retain quote counts; never average, choose between grades, or fill missing dates.
CREATE OR REPLACE TABLE daily_reference AS
WITH normalized AS (
    SELECT "date"::DATE AS trade_date, nullif(lower(trim(market_key)), '') AS market_key,
           nullif(lower(trim(variety)), '') AS variety_key, nullif(lower(trim(grade)), '') AS public_grade,
           modal_per_kg AS quote_value
    FROM prices
)
SELECT trade_date, market_key, variety_key, count(*) AS quote_count,
       CASE WHEN count(*)=1 AND min(quote_value)>0 AND isfinite(min(quote_value)) THEN min(quote_value) END AS reference_price,
       CASE WHEN count(*)=1 THEN min(public_grade) END AS public_grade
FROM normalized
GROUP BY 1,2,3;
