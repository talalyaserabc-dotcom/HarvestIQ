-- R15: share of each size within a variety, by kg.
CREATE TABLE r15_size_share AS
SELECT variety, size, SUM(qty_kg) AS total_qty_kg,
       ROUND(100 * SUM(qty_kg) / SUM(SUM(qty_kg)) OVER (PARTITION BY variety), 2) AS share_pct
FROM sales GROUP BY variety, size ORDER BY variety, size;
