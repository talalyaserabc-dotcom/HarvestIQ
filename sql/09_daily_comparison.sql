-- R12 review output: signed gross price gap in rupees/kg, not a net or weekly gap.
-- Keep every size. No cross-market/day substitution. CA storage needs a separate monthly rule.
CREATE OR REPLACE TABLE daily_comparison AS
WITH paired AS (
    SELECT s.*, r.public_grade, coalesce(r.quote_count,0) AS quote_count,
           r.reference_price,
           CASE WHEN s.market_key IN ('ca store','ca storage','ca-store','ca_store') THEN 'storage_pending'
                WHEN s.market_key IS NULL OR s.variety_key IS NULL OR s.size_key IS NULL THEN 'incomplete_key'
                WHEN r.quote_count IS NULL THEN 'no_quote'
                WHEN r.quote_count<>1 THEN 'ambiguous'
                WHEN r.reference_price IS NULL THEN 'invalid_quote'
                ELSE 'candidate' END AS match_status
    FROM daily_gross s LEFT JOIN daily_reference r USING (trade_date,market_key,variety_key)
)
SELECT * EXCLUDE (reference_price),
       CASE WHEN match_status='candidate' THEN reference_price END AS benchmark_per_kg,
       CASE WHEN match_status='candidate' THEN gross_per_kg - reference_price END AS gross_gap_vs_modal
FROM paired;
