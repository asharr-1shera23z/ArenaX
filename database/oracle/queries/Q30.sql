SELECT m.match_id,m.dispute_deadline
FROM matches m
WHERE m.status='VERIFIED_PENDING_WINDOW' AND NOT EXISTS(SELECT 1
FROM disputes d
WHERE d.match_id=m.match_id AND d.status<>'RESOLVED');
