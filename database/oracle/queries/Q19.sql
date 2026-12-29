SELECT a.match_id,x.team_id team_a,y.team_id team_b
FROM match_participants a
JOIN match_participants b ON a.match_id=b.match_id AND a.slot_no<b.slot_no
JOIN registrations r ON r.registration_id=a.registration_id
JOIN registrations s ON s.registration_id=b.registration_id
JOIN competitors x ON x.competitor_id=r.competitor_id
JOIN competitors y ON y.competitor_id=s.competitor_id
JOIN matches m ON m.match_id=a.match_id
WHERE m.status='FINALIZED' AND x.team_id IS NOT NULL;
