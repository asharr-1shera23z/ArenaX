SELECT t.tournament_id,NVL(SUM(p.amount),0) gross
FROM tournaments t
LEFT JOIN registrations r ON r.tournament_id=t.tournament_id
LEFT JOIN payments p ON p.registration_id=r.registration_id AND p.status='CONFIRMED'
GROUP BY t.tournament_id;
