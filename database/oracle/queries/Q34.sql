SELECT g.name,ROUND(AVG(t.entry_fee),2) avg_fee
FROM tournaments t
JOIN game_titles g ON g.title_id=t.title_id
GROUP BY g.name;
