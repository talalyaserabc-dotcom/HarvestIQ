-- R14: volume by market and week (all sales rows; rate problems do not remove quantity).
CREATE TABLE r14_volume AS
SELECT week_start, market, COUNT(*) AS patti_count, SUM(qty_kg) AS total_qty_kg
FROM sales GROUP BY ALL ORDER BY week_start, market;
