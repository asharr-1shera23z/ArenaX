SELECT competitor_id
FROM registrations
WHERE tournament_id=:first_id
UNION SELECT competitor_id
FROM registrations
WHERE tournament_id=:second_id;
