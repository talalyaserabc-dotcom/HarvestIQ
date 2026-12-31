-- Margin: net received per kg minus price paid per kg, same variety, size and week.
-- Team working definition (the BRD names no margin); confirm with the client. Lots are not linked (O7).
CREATE TABLE t2_margin AS
WITH paid AS (
  SELECT CAST(date_trunc('week', txn_date) AS DATE) AS week_start, variety, size,
         SUM(qty_kg) AS paid_qty_kg, SUM(rate_per_kg * qty_kg) / SUM(qty_kg) AS paid_per_kg
  FROM fact_receipts GROUP BY ALL),
received AS (
  SELECT week_start, variety, size, SUM(qty_kg) AS sold_qty_kg, SUM(net_amount) / SUM(qty_kg) AS net_per_kg
  FROM netted GROUP BY ALL)
SELECT week_start, variety, size, paid_qty_kg, sold_qty_kg,
       ROUND(paid_per_kg, 2) AS paid_per_kg, ROUND(net_per_kg, 2) AS net_received_per_kg,
       ROUND(net_per_kg - paid_per_kg, 2) AS margin_per_kg
FROM paid JOIN received USING (week_start, variety, size)
ORDER BY week_start, variety, size;
