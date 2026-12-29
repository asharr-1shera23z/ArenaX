SELECT t.name,COUNT(r.registration_id) entries
FROM teams t
LEFT JOIN competitors c ON c.team_id=t.team_id
LEFT JOIN registrations r ON r.competitor_id=c.competitor_id
GROUP BY t.name;
