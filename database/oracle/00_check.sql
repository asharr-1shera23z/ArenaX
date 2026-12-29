SELECT USER, SYS_CONTEXT('USERENV','CURRENT_SCHEMA') current_owner, SYSTIMESTAMP FROM dual;
SELECT privilege FROM session_privs ORDER BY privilege;
SELECT tablespace_name,bytes,max_bytes FROM user_ts_quotas;
SELECT object_name,object_type,status FROM user_objects ORDER BY object_name;
