SELECT team_id,name
FROM teams
WHERE LOWER(name) LIKE '%'||LOWER(:term)||'%'
ORDER BY name;
