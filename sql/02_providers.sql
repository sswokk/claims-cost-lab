-- Use a secondary key to give a reproducible top 10 when totals tie.
WITH totals AS (
    SELECT provider_id, COUNT(*) AS claim_count, SUM(paid_cents) AS cents
    FROM claims GROUP BY provider_id
)
SELECT ROW_NUMBER() OVER (ORDER BY cents DESC,provider_id) AS place_no,
       provider_id,claim_count,cents/100.0 AS net_usd,
       ROUND(cents/100.0/claim_count,2) AS mean_usd
FROM totals ORDER BY cents DESC,provider_id LIMIT 10;
