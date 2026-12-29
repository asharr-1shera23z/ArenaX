SELECT p.slot_no,p.registration_id,g.game_no,CASE p.slot_no WHEN 1 THEN g.score_a ELSE g.score_b END points
FROM match_participants p
JOIN match_games g ON g.match_id=p.match_id
WHERE p.match_id=:match_id
ORDER BY g.game_no,p.slot_no;
