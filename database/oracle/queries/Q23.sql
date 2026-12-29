SELECT tournament_id,confirmed_count
FROM v_tournament_revenue
WHERE confirmed_count>(SELECT AVG(confirmed_count)
FROM v_tournament_revenue);
