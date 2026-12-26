-- A member can have other types of care outside this extract.
SELECT b.age_band,COUNT(*) AS roster_size,
       SUM(CASE WHEN seen.member_id IS NULL THEN 1 ELSE 0 END) AS without_included_claims
FROM beneficiaries b
LEFT JOIN (SELECT DISTINCT member_id FROM claims) seen ON seen.member_id=b.member_id
GROUP BY b.age_band ORDER BY b.age_band;
