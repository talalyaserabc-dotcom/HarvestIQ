-- Define days_to_payment once, in calendar days. Never treat missing or pre-sale payments as zero.
-- The date flags remain available for audit, including payments before sale.
CREATE OR REPLACE TABLE sales_payments AS
SELECT *, CASE WHEN pay_date_status = 'ok'
               THEN date_diff('day', txn_date, pay_date) END AS days_to_payment
FROM clean_sales;
