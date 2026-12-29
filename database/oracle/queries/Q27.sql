WITH fixtures AS (SELECT p.registration_id,m.status
FROM stages s
JOIN matches m ON m.stage_id=s.stage_id
JOIN match_participants p ON p.match_id=m.match_id
WHERE s.format='LEAGUE' AND s.tournament_id=:league_id) SELECT r.competitor_id
FROM registrations r
WHERE r.tournament_id=:league_id AND EXISTS(SELECT 1
FROM fixtures f
WHERE f.registration_id=r.registration_id) AND NOT EXISTS(SELECT 1
FROM fixtures f
WHERE f.registration_id=r.registration_id AND f.status<>'FINALIZED');
