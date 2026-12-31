-- Price paid (member receipts: Collection and Purchase rows) against each public market's modal that day.
-- Team working definition, not a BRD measure. Receipts stay out of sales measures (D5).
CREATE TABLE t1_price_paid_vs_market AS
SELECT r.receipt_id, CAST(r.txn_date AS DATE) AS receipt_date, r.variety, r.size, r.qty_kg,
       p.market AS benchmark_market,
       ROUND(r.rate_per_kg, 2) AS paid_per_kg,
       ROUND(p.modal_per_kg, 2) AS modal_per_kg,
       ROUND(r.rate_per_kg - p.modal_per_kg, 2) AS paid_gap_vs_modal
FROM fact_receipts r JOIN price_day p
  ON p.variety = r.variety AND p.trade_date = CAST(r.txn_date AS DATE)
ORDER BY r.receipt_id, benchmark_market;
