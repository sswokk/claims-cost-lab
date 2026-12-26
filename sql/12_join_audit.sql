-- The last row deliberately repeats dollars to demonstrate a common join error.
SELECT 'A. Claims' AS method,COUNT(*) AS row_count, SUM(paid_cents)/100.0 AS net_usd FROM claims
UNION ALL
SELECT 'B. First diagnosis',COUNT(*),SUM(paid_cents)/100.0 FROM claim_facts
UNION ALL
SELECT 'C. All diagnoses (incorrect)',COUNT(*),SUM(c.paid_cents)/100.0
FROM claims c LEFT JOIN claim_diagnoses d ON d.claim_id=c.claim_id;
