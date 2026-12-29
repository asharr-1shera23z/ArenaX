SELECT TO_CHAR(SYS_EXTRACT_UTC(recorded_at),'YYYY-MM') month_key,SUM(amount) net
FROM (SELECT recorded_at,amount
FROM payments
WHERE status='CONFIRMED'
UNION ALL SELECT recorded_at,-amount
FROM refunds
WHERE status='RECORDED')
GROUP BY TO_CHAR(SYS_EXTRACT_UTC(recorded_at),'YYYY-MM');
