-- R18: Azadpur against Parala, same variety, size and week, after deductions. Only weeks with both.
CREATE TABLE r18_azadpur_vs_parala AS
SELECT a.week_start, a.variety, a.size,
       a.total_qty_kg AS azadpur_qty_kg, a.net_per_kg AS azadpur_net_per_kg,
       p.total_qty_kg AS parala_qty_kg, p.net_per_kg AS parala_net_per_kg,
       ROUND(a.net_per_kg - p.net_per_kg, 2) AS azadpur_minus_parala,
       CASE WHEN a.net_per_kg > p.net_per_kg THEN 'Azadpur'
            WHEN a.net_per_kg < p.net_per_kg THEN 'Parala' ELSE 'Equal' END AS better_market
FROM r17_net_realisation a JOIN r17_net_realisation p USING (week_start, variety, size)
WHERE a.market = 'Azadpur' AND p.market = 'Parala'
ORDER BY week_start, variety, size;

-- Month view of the same comparison (acceptance test 4: Royal Delicious, M, August).
CREATE TABLE r18_monthly AS
SELECT sale_month, variety, size, market, COUNT(*) AS patti_count, SUM(qty_kg) AS total_qty_kg,
       ROUND(SUM(net_amount) / SUM(qty_kg), 2) AS net_per_kg
FROM netted WHERE market IN ('Azadpur', 'Parala')
GROUP BY ALL ORDER BY sale_month, variety, size, market;
