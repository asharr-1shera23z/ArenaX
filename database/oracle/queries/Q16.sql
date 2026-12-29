SELECT f.user_id,COUNT(a.match_id) assignments
FROM referees f
LEFT JOIN referee_assignments a ON a.referee_id=f.user_id
GROUP BY f.user_id;
