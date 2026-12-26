-- A repeat claimant has at least two included claims. This need not mean readmission.
WITH by_member AS (
  SELECT member_id,COUNT(*) AS n,SUM(paid_cents) AS cents
  FROM claims GROUP BY member_id HAVING COUNT(*)>=2
)
SELECT CASE WHEN n<=4 THEN '2-4' WHEN n<=9 THEN '5-9' ELSE '10+' END AS claim_band,
       COUNT(*) AS members, SUM(n) AS claim_count, SUM(cents)/100.0 AS net_usd
FROM by_member
GROUP BY CASE WHEN n<=4 THEN '2-4' WHEN n<=9 THEN '5-9' ELSE '10+' END
ORDER BY MIN(n);
