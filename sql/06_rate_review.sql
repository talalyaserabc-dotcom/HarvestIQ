-- Classify the written rate using the billed amount and kg. Keep every row for reconciliation.
-- Design D1/D2: candidate bases are kg, box and quintal. This is a review tolerance, not client approval.
CREATE OR REPLACE TEMP MACRO review_tolerance() AS 0.05;

CREATE OR REPLACE TABLE rate_review AS
WITH alternatives AS (
    SELECT t.row_id, b.basis, b.kg_per_basis,
           abs(t.gross_amount - t.rate_as_written * t.qty_kg / b.kg_per_basis)
              / nullif(t.qty_kg,0) AS residual_per_kg
    FROM sales_payments t
    CROSS JOIN (VALUES ('kg',1), ('box',24), ('quintal',100)) b(basis,kg_per_basis)
    WHERE t.qty_kg > 0 AND isfinite(t.qty_kg) AND t.rate_as_written>0 AND t.gross_amount>0
), choices AS (
    SELECT row_id, min(residual_per_kg) AS best_residual,
           count(*) FILTER (WHERE residual_per_kg <= review_tolerance() + 1e-9) AS basis_count,
           arg_min(basis,residual_per_kg) AS nearest_basis,
           arg_min(kg_per_basis,residual_per_kg) AS divisor
    FROM alternatives GROUP BY row_id
)
SELECT t.*, c.best_residual,
       CASE WHEN c.row_id IS NULL THEN 'invalid_input'
            WHEN c.basis_count=0 THEN 'unplaced'
            WHEN c.basis_count>1 THEN 'ambiguous'
            ELSE 'eligible' END AS rate_status,
       CASE WHEN c.basis_count=1 THEN c.nearest_basis END AS rate_basis,
       CASE WHEN c.basis_count=1 THEN t.rate_as_written / c.divisor END AS rate_per_kg
FROM sales_payments t LEFT JOIN choices c USING(row_id);
