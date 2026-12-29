SELECT t.name,p.gamer_tag,u.display_name,m.member_role
FROM teams t
JOIN roster_memberships m ON m.team_id=t.team_id
JOIN players p ON p.player_id=m.player_id
JOIN users u ON u.user_id=p.player_id
WHERE t.team_id=:team_id AND m.left_at IS NULL;
