SELECT t.name,g.name title
FROM tournaments t
JOIN game_titles g ON g.title_id=t.title_id
WHERE g.name=:title AND t.modality=:mode_name;
