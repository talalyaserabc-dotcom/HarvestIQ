-- Base views. Every measure reads from these, so each rule is written once (BRD R10).
CREATE VIEW sales AS
SELECT *, CAST(date_trunc('week', txn_date) AS DATE) AS week_start,
       strftime(txn_date, '%Y-%m') AS sale_month
FROM fact_pattis;

-- Rows usable for price measures: the rate agrees with AMOUNT (decision D2).
CREATE VIEW priced AS SELECT * FROM sales WHERE rate_per_kg IS NOT NULL;
-- Rows usable for net measures: every deduction is known (open point O1).
CREATE VIEW netted AS SELECT * FROM priced WHERE net_amount IS NOT NULL;

-- One public price per market, variety and day (mean if more than one grade is reported).
CREATE VIEW price_day AS
SELECT CAST(trade_date AS DATE) AS trade_date, market, variety, AVG(modal_per_kg) AS modal_per_kg
FROM market_prices GROUP BY ALL;

-- Benchmark for each sale (R12). CA store: mean Azadpur modal of the sale month (D11; formula open, O3).
CREATE VIEW benchmark AS
SELECT s.patti_id, p.modal_per_kg
FROM sales s JOIN price_day p
  ON p.market = s.market AND p.variety = s.variety AND p.trade_date = CAST(s.txn_date AS DATE)
WHERE s.market <> 'CA store'
UNION ALL
SELECT s.patti_id, m.modal_per_kg
FROM sales s JOIN (SELECT variety, strftime(trade_date, '%Y-%m') AS sale_month, AVG(modal_per_kg) AS modal_per_kg
                   FROM price_day WHERE market = 'Azadpur' GROUP BY ALL) m
  USING (variety, sale_month)
WHERE s.market = 'CA store';
