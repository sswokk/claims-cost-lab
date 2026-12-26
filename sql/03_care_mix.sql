-- Compare how much of the workload and of net payments comes from each setting.
WITH mix AS (
  SELECT care_type, COUNT(*) AS n, SUM(paid_cents) AS cents FROM claims GROUP BY care_type
)
SELECT care_type, n AS claim_count, cents/100.0 AS net_usd,
       ROUND(cents/100.0/n,2) AS mean_usd,
       ROUND(100.0*n/SUM(n) OVER (),2) AS pct_claims,
       ROUND(100.0*cents/NULLIF(SUM(cents) OVER (),0),2) AS pct_net
FROM mix ORDER BY cents DESC;
