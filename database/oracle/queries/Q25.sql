SELECT player_id
FROM players p
WHERE NOT EXISTS(SELECT 1
FROM registered_roster rr
WHERE rr.player_id=p.player_id) AND NOT EXISTS(SELECT 1
FROM competitors c
JOIN registrations r ON r.competitor_id=c.competitor_id
WHERE c.player_id=p.player_id);
