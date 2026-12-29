SELECT t.name
FROM tournaments t
WHERE t.status='COMPLETED' AND EXISTS(SELECT 1
FROM v_pending_payouts v
WHERE v.tournament_id=t.tournament_id);
