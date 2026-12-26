-- Attribute each claim once to the first listed ICD-9 diagnosis.
WITH dx AS (
  SELECT primary_dx, COUNT(*) AS claim_count,SUM(paid_cents) AS cents
  FROM claim_facts GROUP BY primary_dx
)
SELECT DENSE_RANK() OVER(ORDER BY cents DESC) AS payment_rank,
       primary_dx,claim_count,cents/100.0 AS net_usd
FROM dx ORDER BY cents DESC,primary_dx;
