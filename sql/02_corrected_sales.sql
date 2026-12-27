-- Apply verified Week 2 corrections at one row per loaded transaction.
-- Preserve original categories; do not join individual edit events to sales.
CREATE OR REPLACE TABLE corrected_sales AS
WITH one_edit_row AS (
    SELECT row_id,
        max(new_value) FILTER (WHERE field_key = 'market') AS market_new,
        max(new_value) FILTER (WHERE field_key = 'variety') AS variety_new,
        max(new_value) FILTER (WHERE field_key = 'grade') AS grade_new,
        count(*) AS correction_count
    FROM checked_edits
    GROUP BY row_id
)
SELECT c.row_id, c.source_file, c.source_row,
       c.txn_date AS txn_date_text, c.pay_date AS pay_date_text,
       c.market AS market_original, c.variety AS variety_original, c.grade AS grade_original,
       trim(coalesce(e.market_new, c.market)) AS market,
       trim(coalesce(e.variety_new, c.variety)) AS variety,
       trim(coalesce(e.grade_new, c.grade)) AS grade,
       c.qty_kg, c.rate AS rate_raw, c.amount AS amount_raw,
       c.freight AS freight_raw, c.commission AS commission_raw,
       coalesce(e.correction_count, 0) AS correction_count
FROM clean_tx c
LEFT JOIN one_edit_row e USING (row_id);
