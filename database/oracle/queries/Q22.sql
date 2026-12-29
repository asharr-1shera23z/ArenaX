SELECT s.name,r.tournament_id,r.placement,x.amount
FROM sponsors s
JOIN sponsorships x ON x.sponsor_id=s.sponsor_id
JOIN registrations r ON r.registration_id=x.registration_id
WHERE s.sponsor_id=:sponsor_id;
