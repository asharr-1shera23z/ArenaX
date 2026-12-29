SELECT a.referee_id,COUNT(DISTINCT m.match_id) completed,COUNT(DISTINCT d.dispute_id) cases
FROM referee_assignments a
JOIN matches m ON m.match_id=a.match_id
LEFT JOIN disputes d ON d.match_id=m.match_id
WHERE m.status='FINALIZED'
GROUP BY a.referee_id;
