-- Group eligible sales by day, project market, corrected variety and client size.
-- Keep client size as a reporting dimension. Use the billed amount, not the reconstructed rate.
CREATE OR REPLACE TABLE daily_gross AS
SELECT txn_date AS trade_date,
       nullif(lower(trim(market)), '') AS market_key,
       nullif(lower(trim(variety)), '') AS variety_key,
       nullif(lower(trim(grade)), '') AS size_key,
       count(*) AS patti_count, sum(qty_kg) AS total_qty_kg, sum(gross_amount) AS total_gross,
       sum(gross_amount) / nullif(sum(qty_kg),0) AS gross_per_kg
FROM rate_review
WHERE rate_status='eligible'
GROUP BY 1,2,3,4;
