SELECT p.player_id
FROM players p
WHERE EXISTS(SELECT 1
FROM tournaments t
WHERE t.tournament_id IN (:first_id,:second_id)) AND NOT EXISTS(SELECT 1
FROM tournaments t
WHERE t.tournament_id IN (:first_id,:second_id) AND NOT EXISTS(SELECT 1
FROM registered_roster rr
WHERE rr.player_id=p.player_id AND rr.tournament_id=t.tournament_id));
