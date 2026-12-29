-- Run first before 05, then after 05. Save both outputs.
EXPLAIN PLAN SET STATEMENT_ID = 'AX_CAPACITY_TEST' FOR
SELECT COUNT(*) FROM registrations WHERE tournament_id=1 AND status='CONFIRMED';
SELECT plan_table_output FROM TABLE(DBMS_XPLAN.DISPLAY('PLAN_TABLE','AX_CAPACITY_TEST','TYPICAL'));
