-- Age is the age reached during 2009. This export is additive at every level.
SELECT SUBSTR(c.start_date,1,7) AS service_month,c.care_type,b.age_band,
       COUNT(*) AS claim_count,SUM(c.paid_cents) AS paid_cents,
       SUM(CASE WHEN c.paid_cents<0 THEN 1 ELSE 0 END) AS negative_count,
       SUM(CASE WHEN c.paid_cents=0 THEN 1 ELSE 0 END) AS zero_count
FROM claims c JOIN beneficiaries b ON b.member_id=c.member_id
GROUP BY SUBSTR(c.start_date,1,7),c.care_type,b.age_band
ORDER BY service_month,c.care_type,b.age_band;
