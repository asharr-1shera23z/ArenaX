SELECT t.tournament_id,COUNT(r.registration_id) confirmed
FROM tournaments t
LEFT JOIN registrations r ON r.tournament_id=t.tournament_id AND r.status='CONFIRMED'
GROUP BY t.tournament_id;
