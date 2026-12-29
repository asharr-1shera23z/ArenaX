SELECT r.registration_id,COALESCE(t.name,p.gamer_tag) entrant
FROM registrations r
JOIN competitors c ON c.competitor_id=r.competitor_id
LEFT JOIN teams t ON t.team_id=c.team_id
LEFT JOIN players p ON p.player_id=c.player_id
WHERE r.tournament_id=:event_id;
