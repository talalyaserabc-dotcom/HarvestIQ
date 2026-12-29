-- Builds the transaction staging input and keeps all rows for reconciliation.
SELECT row_id, source_file, source_row, status, set_aside_reason
FROM raw_pattis;
