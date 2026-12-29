SELECT a.match_id previous_match,b.match_id next_match,l.target_slot
FROM matches a
JOIN bracket_links l ON l.source_match_id=a.match_id
JOIN matches b ON b.match_id=l.target_match_id
WHERE a.stage_id=:stage_id;
