-- Does net payment move with claim volume or payment size?
SELECT SUBSTR(start_date,1,7) AS service_month,
       COUNT(*) AS claim_count, SUM(paid_cents)/100.0 AS net_usd,
       ROUND(AVG(paid_cents)/100.0,2) AS mean_usd
FROM claims
GROUP BY SUBSTR(start_date,1,7)
ORDER BY service_month;
