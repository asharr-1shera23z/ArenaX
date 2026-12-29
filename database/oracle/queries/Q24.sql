SELECT h.team_id
FROM v_team_history h
WHERE h.tournament_id=:event_id AND h.status='CONFIRMED' AND NOT EXISTS(SELECT 1
FROM match_participants p
JOIN registrations r ON r.registration_id=p.registration_id
JOIN competitors c ON c.competitor_id=r.competitor_id
JOIN v_public_results v ON v.match_id=p.match_id
WHERE c.team_id=h.team_id AND v.tournament_id=h.tournament_id AND v.winner_registration_id<>r.registration_id);
