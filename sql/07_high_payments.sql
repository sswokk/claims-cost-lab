-- Exploratory screen only. Use positive payments in groups of 30+ at the same
-- setting and first diagnosis. Each claim contributes to its own group mean.
WITH peer AS (
  SELECT claim_id,care_type,primary_dx,paid_cents,
         COUNT(*) OVER(PARTITION BY care_type,primary_dx) AS group_size,
         SUM(paid_cents) OVER(PARTITION BY care_type,primary_dx) AS group_cents
  FROM claim_facts WHERE paid_cents>0 AND primary_dx<>'Unknown'
)
SELECT claim_id,care_type,primary_dx,group_size,paid_cents/100.0 AS paid_usd,
       ROUND(group_cents/100.0/group_size,2) AS peer_mean_usd,
       ROUND(paid_cents*1.0*group_size/group_cents,2) AS multiple
FROM peer WHERE group_size>=30 AND paid_cents*group_size>3*group_cents
ORDER BY paid_cents DESC,claim_id;
