SELECT registration_id,TO_CHAR(registered_at,'YYYY-MM-DD HH24:MI TZH:TZM') stamp
FROM registrations
WHERE tournament_id=:event_id;
