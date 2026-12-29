SELECT competitor_id,COUNT(*) wins
FROM v_public_results
GROUP BY competitor_id
ORDER BY wins DESC;
