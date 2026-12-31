-- R13: days from dispatch (TXN_DATE, D9) to full payment (D10). Early dates are kept and counted (A7).
CREATE TABLE r13_payment_delay AS
SELECT agent, market, COUNT(*) AS paid_pattis,
       ROUND(AVG(days_to_payment), 1) AS avg_days,
       MEDIAN(days_to_payment) AS median_days,
       CAST(MAX(days_to_payment) AS INTEGER) AS max_days,
       COUNT(*) FILTER (WHERE days_to_payment < 0) AS paid_before_dispatch_rows
FROM sales WHERE days_to_payment IS NOT NULL
GROUP BY ALL ORDER BY avg_days DESC, agent, market;

CREATE TABLE r13_unpaid AS
SELECT agent, market, COUNT(*) AS unpaid_pattis, ROUND(SUM(gross_amount), 2) AS unpaid_gross_amount,
       CAST(MIN(txn_date) AS DATE) AS oldest_dispatch
FROM sales WHERE days_to_payment IS NULL
GROUP BY ALL ORDER BY unpaid_gross_amount DESC, agent, market;
