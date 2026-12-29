SELECT tournament_id,MAX(amount) largest,MIN(amount) smallest
FROM prize_allocations
GROUP BY tournament_id
HAVING COUNT(*)>=1;
