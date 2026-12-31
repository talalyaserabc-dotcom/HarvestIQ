-- Price received against market price, weekly (design document section 7, weekly_comparison).
-- Only pattis that have a benchmark are used on both sides, so the gap compares like with like.
CREATE TABLE t3_net_vs_modal AS
SELECT s.week_start, s.market, s.variety, s.size, COUNT(*) AS patti_count, SUM(s.qty_kg) AS total_qty_kg,
       ROUND(SUM(s.net_amount) / SUM(s.qty_kg), 2) AS net_per_kg,
       ROUND(SUM(b.modal_per_kg * s.qty_kg) / SUM(s.qty_kg), 2) AS modal_per_kg,
       ROUND((SUM(s.net_amount) - SUM(b.modal_per_kg * s.qty_kg)) / SUM(s.qty_kg), 2) AS net_gap_vs_modal
FROM netted s JOIN benchmark b USING (patti_id)
GROUP BY ALL ORDER BY week_start, market, variety, size;
