SELECT tournament_id,name,deadline
FROM tournaments
WHERE status='OPEN' AND deadline>SYSTIMESTAMP
ORDER BY deadline;
