-- R16: commission, freight and labour per kg on every patti, in one form (line-by-line net).
CREATE TABLE r16_patti_deductions AS
SELECT patti_id, CAST(txn_date AS DATE) AS sale_date, market, variety, size, qty_kg,
       ROUND(gross_amount, 2) AS gross_amount,
       ROUND(commission_total, 2) AS commission_total,
       ROUND(freight_total, 2) AS freight_total,
       ROUND(labour_total, 2) AS labour_total,
       ROUND(net_amount, 2) AS net_amount,
       ROUND(commission_total / qty_kg, 2) AS commission_per_kg,
       ROUND(freight_total / qty_kg, 2) AS freight_per_kg,
       ROUND(labour_total / qty_kg, 2) AS labour_per_kg,
       ROUND(net_amount / qty_kg, 2) AS net_per_kg
FROM netted ORDER BY patti_id;

CREATE TABLE r16_excluded AS
SELECT patti_id, market,
       CASE WHEN rate_per_kg IS NULL THEN 'rate does not agree with amount (D2)'
            ELSE 'freight not written and no agreed default (O1)' END AS reason
FROM sales WHERE rate_per_kg IS NULL OR net_amount IS NULL ORDER BY patti_id;
