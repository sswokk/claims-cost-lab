-- Different IDs can still describe similar billing. These are review candidates.
-- Zero rows in the inner query is a valid result. Records are kept in all totals.
WITH candidates AS (
  SELECT member_id,provider_id,care_type,start_date,end_date,paid_cents,primary_dx,
         COUNT(*) AS n
  FROM claim_facts
  GROUP BY member_id,provider_id,care_type,start_date,end_date,paid_cents,primary_dx
  HAVING COUNT(*)>1
)
SELECT COUNT(*) AS candidate_groups, COALESCE(SUM(n),0) AS rows_for_review,
       COALESCE(SUM(n-1),0) AS extra_rows FROM candidates;
