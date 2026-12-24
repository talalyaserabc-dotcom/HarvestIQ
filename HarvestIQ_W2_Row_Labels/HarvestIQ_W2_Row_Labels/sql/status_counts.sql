-- Rows per status. A blank status means a row has not been labelled yet.
-- Before labelling: (blank) = total rows. After labelling: (blank) = 0 and the three labels add up to the total.
SELECT status, rows
FROM (
    SELECT CASE WHEN status IS NULL OR status = '' THEN '(blank)' ELSE status END AS status,
           COUNT(*) AS rows
    FROM raw_pattis
    GROUP BY 1
)
ORDER BY CASE status WHEN '(blank)' THEN 0 WHEN 'loaded' THEN 1 WHEN 'loaded_with_correction' THEN 2 ELSE 3 END;
