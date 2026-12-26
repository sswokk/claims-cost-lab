WITH monthly AS (
  SELECT SUBSTR(start_date,1,7) AS service_month,care_type,SUM(paid_cents) AS cents
  FROM claims GROUP BY SUBSTR(start_date,1,7),care_type
)
SELECT care_type,service_month,cents/100.0 AS net_usd,
       SUM(cents) OVER (PARTITION BY care_type ORDER BY service_month
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)/100.0 AS cumulative_usd
FROM monthly ORDER BY care_type,service_month;
