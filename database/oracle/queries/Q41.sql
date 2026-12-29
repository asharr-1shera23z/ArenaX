SELECT competitor_id
FROM registrations
WHERE tournament_id=:open_id
MINUS SELECT competitor_id
FROM registrations
WHERE tournament_id=:open_id AND status='CONFIRMED';
