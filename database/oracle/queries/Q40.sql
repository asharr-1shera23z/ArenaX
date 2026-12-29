SELECT competitor_id
FROM registrations
WHERE tournament_id=:first_id
INTERSECT SELECT competitor_id
FROM registrations
WHERE tournament_id=:second_id;
