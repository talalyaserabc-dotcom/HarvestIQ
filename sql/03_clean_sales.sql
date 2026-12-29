-- Parse the four source date formats (day first unless ISO) and label date quality.
-- Preserve invalid and missing dates as NULL, with separate flags; no imputation.
CREATE OR REPLACE TEMP MACRO parse_patti_date(input_text) AS
    try_strptime(nullif(trim(input_text::VARCHAR), ''),
        ['%Y-%m-%d', '%d-%m-%Y', '%d/%m/%y', '%d-%b-%y'])::DATE;

CREATE OR REPLACE TABLE clean_sales AS
WITH typed AS (
    SELECT *, parse_patti_date(txn_date_text) AS txn_date,
           parse_patti_date(pay_date_text) AS pay_date,
           try_cast(trim(amount_raw) AS DECIMAL(20,2)) AS gross_amount,
           try_cast(trim(rate_raw) AS DECIMAL(20,4)) AS rate_as_written
    FROM corrected_sales
)
SELECT *, date_trunc('week', txn_date)::DATE AS sale_week,
       CASE WHEN nullif(trim(txn_date_text),'') IS NULL THEN 'missing'
            WHEN txn_date IS NULL THEN 'invalid' ELSE 'ok' END AS txn_date_status,
       CASE WHEN nullif(trim(pay_date_text),'') IS NULL THEN 'missing'
            WHEN pay_date IS NULL THEN 'invalid'
            WHEN txn_date IS NULL THEN 'no_txn_date'
            WHEN pay_date < txn_date THEN 'before_sale' ELSE 'ok' END AS pay_date_status
FROM typed;
