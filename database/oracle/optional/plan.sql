-- Run first before 05, then after 05. Save both outputs.
EXPLAIN PLAN FOR SELECT COUNT(*) FROM registrations WHERE tournament_id=1 AND status='CONFIRMED';
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY());
