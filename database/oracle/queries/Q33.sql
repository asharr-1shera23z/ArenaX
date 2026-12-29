SELECT tournament_id,COUNT(*) entries
FROM registrations
GROUP BY tournament_id
HAVING COUNT(*)>:minimum;
