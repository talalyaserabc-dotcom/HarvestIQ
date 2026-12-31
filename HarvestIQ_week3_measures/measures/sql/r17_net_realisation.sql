-- R17: kg-weighted net realisation per kg by market, variety, size and week.
CREATE TABLE r17_net_realisation AS
SELECT week_start, market, variety, size, COUNT(*) AS patti_count, SUM(qty_kg) AS total_qty_kg,
       ROUND(SUM(gross_amount) / SUM(qty_kg), 2) AS gross_per_kg,
       ROUND(SUM(commission_total) / SUM(qty_kg), 2) AS commission_per_kg,
       ROUND(SUM(freight_total) / SUM(qty_kg), 2) AS freight_per_kg,
       ROUND(SUM(labour_total) / SUM(qty_kg), 2) AS labour_per_kg,
       ROUND(SUM(net_amount) / SUM(qty_kg), 2) AS net_per_kg
FROM netted GROUP BY ALL ORDER BY week_start, market, variety, size;
