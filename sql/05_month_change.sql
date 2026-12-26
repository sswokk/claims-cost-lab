-- All 12 months are present. January has no comparison month in this extract.
WITH monthly AS (
  SELECT SUBSTR(start_date,1,7) AS service_month, SUM(paid_cents) AS cents,
         COUNT(*) AS n FROM claims GROUP BY SUBSTR(start_date,1,7)
), previous AS (
  SELECT *,LAG(cents) OVER (ORDER BY service_month) AS prev_cents,
           LAG(n) OVER (ORDER BY service_month) AS prev_n FROM monthly
)
SELECT service_month, n AS claim_count,cents/100.0 AS net_usd,
       (cents-prev_cents)/100.0 AS delta_usd,
       ROUND(100.0*(cents-prev_cents)/NULLIF(prev_cents,0),2) AS growth_pct,
       ROUND((n-prev_n)*1.0*prev_cents/NULLIF(prev_n,0)/100.0,2) AS volume_usd,
       ROUND((cents-n*1.0*prev_cents/NULLIF(prev_n,0))/100.0,2) AS mean_change_usd
FROM previous ORDER BY service_month;
