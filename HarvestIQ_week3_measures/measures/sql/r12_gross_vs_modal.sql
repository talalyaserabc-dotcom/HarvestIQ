-- R12: gross price per kg by market, variety, size and day, against the public modal price.
CREATE TABLE r12_gross_vs_modal AS
SELECT CAST(s.txn_date AS DATE) AS sale_date, s.market, s.variety, s.size,
       COUNT(*) AS patti_count, SUM(s.qty_kg) AS total_qty_kg,
       ROUND(SUM(s.gross_amount) / SUM(s.qty_kg), 2) AS gross_per_kg,
       ROUND(MAX(b.modal_per_kg), 2) AS modal_per_kg,
       ROUND(SUM(s.gross_amount) / SUM(s.qty_kg) - MAX(b.modal_per_kg), 2) AS gross_gap_vs_modal
FROM priced s JOIN benchmark b USING (patti_id)
GROUP BY ALL ORDER BY sale_date, market, variety, size;

CREATE TABLE r12_unmatched AS
SELECT s.patti_id, CAST(s.txn_date AS DATE) AS sale_date, s.market, s.variety, s.size,
       CASE WHEN s.variety NOT IN (SELECT variety FROM price_day) THEN 'variety has no public price series'
            WHEN s.market <> 'CA store' AND s.market NOT IN (SELECT market FROM price_day)
                 THEN 'no public market assigned (O2)'
            ELSE 'no public price for this market, variety and date' END AS reason
FROM priced s ANTI JOIN benchmark b USING (patti_id) ORDER BY patti_id;
