SELECT match_id,scheduled_at
FROM matches
WHERE status='SCHEDULED' AND scheduled_at BETWEEN TO_TIMESTAMP_TZ(:from_time,'YYYY-MM-DD HH24:MI TZH:TZM') AND TO_TIMESTAMP_TZ(:to_time,'YYYY-MM-DD HH24:MI TZH:TZM')
ORDER BY scheduled_at;
