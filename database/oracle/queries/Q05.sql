SELECT registration_id,registered_at
FROM registrations
WHERE tournament_id=:event_id AND status='CONFIRMED'
ORDER BY registered_at,registration_id;
