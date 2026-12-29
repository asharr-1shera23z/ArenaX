# FreeSQL · Ashar aur Zarak

1. [FreeSQL](https://freesql.com/) kholo, Sign In se apna Oracle account use karo. Dono same available database version choose karo. Navigator mein personal schema select karo. HR sample ya anonymous session pe DDL mat chalao.
2. Personal schema ke connection details / Connect panel mein external SQL*Net ya Python example kholo. Agar schema password set karna ho to private password set karo. Oracle website login aur database password alag ho sakte hain. Exact username, password aur DSN [root setup](../../DATABASE_SETUP.md) ki .env mein rakho. Host, service, port ya region guess mat karo. TCPS aur certificate verification settings jaisi mili hain waisi rakho. Agar guide extra wallet ya driver options maange to private files repo se bahar rakho aur scripts/connections.py mein matching private environment options add karo. Current helper direct DSN use karta hai. Verification disable mat karo. [Oracle overview](https://www.oracle.com/database/technologies/oracle-free-sql/).
3. PowerShell repo root par ye commands chalao.

~~~powershell
.venv\Scripts\python scripts/test_oracle_connection.py
.venv\Scripts\python scripts/oracle_run.py check
~~~

Username aur server timestamp aana chahiye. Browser worksheet mein 00_check.sql ka pehla SELECT chala kar owner compare karo. session_privs, quota aur user_objects dekho. CREATE TABLE, SEQUENCE, VIEW, PROCEDURE, TRIGGER aur required space verify karo. Empty quota output se unlimited quota assume mat karo. Agar object names already hain to setup roko, .env aur schema verify karo.

## Manual worksheet route

VS Code mein database/oracle/ folder kholo. Neeche har file ko alag open karo, Ctrl+A, Ctrl+C, blank worksheet mein paste karo. Single SELECT ya one DDL select karke Run Statement. Multiple statements aur PL/SQL ke liye Run Script agar available ho. Slash apni line pe rehne do. Agar sirf Run Statement hai to ek PL/SQL block BEGIN/DECLARE/CREATE se last END; tak select karo aur trailing slash skip karo. Ek error par agla step rok do. DDL implicit commit karta hai. Fresh dedicated schema mein hi install karo.

| Order | File | Check |
|---|---|---|
| 0 | 00_check.sql | USER apna ho aur names free hon |
| 1 | 01_schema.sql | 35 tables, keys, indexes, sequence. Circular FK last mein add hoti hai |
| 2 | 02_seed.sql | Complete block ek dafa run karo. Success pe COMMIT, error pe ROLLBACK. Is file ko split karke partial commit mat karo |
| 3 | 03_rules.sql | Triggers aur ARENA spec/body compile karo. SELECT name,line,text FROM user_errors; check karo |
| 4 | 04_views.sql | 6 views compile hon |
| 4a | optional/plan.sql | Agar available hai to plan ka screenshot lo |
| 5 | 05_indexes.sql | Same optional plan dobara chalao. Scan, rows, cost aur index name compare karo. Small data par same plan possible hai |
| 6 | 06_counts.sql | actual_rows aur seed_rows har table pe match karein. 56 tournaments, 229 registrations, 172 matches |
| 7 | queries/Q01.sql through Q48.sql | Ashar 01–24, Zarak 25–48. Ek waqt pe ek SELECT. Bind prompt mein catalog ke sample values do. Prompt unavailable ho to Python route use karo |
| 8 | 07_tests.sql | Fresh seed mein errors, invalid objects aur violation queries empty hon. Negative tests handle ho kar block finish ho. Retirement preview ke baad rollback |
| 9 | 08_lifecycle.sql | Sirf test schema. Temporary clock shift ke saath four-team bracket, correction-free final aur payout rollback. Sequence numbers wapas nahi aate |

## Python alternative

Manual install aur auto install mein se ek choose karo. Empty personal schema par install 01–05 chalata hai. Large browser paste ya PL/SQL size issue se bachne ke liye ye route prefer karo. Seed ke individual statements ek connection se chalte hain, is liye remote network par waqt lag sakta hai. Before-index experiment ke liye manual route lo.

~~~powershell
.venv\Scripts\python scripts/oracle_run.py install
.venv\Scripts\python scripts/oracle_run.py verify
.venv\Scripts\python scripts/oracle_run.py queries > evidence/oracle-results.txt
.venv\Scripts\python scripts/oracle_run.py test
.venv\Scripts\python scripts/oracle_run.py lifecycle
.venv\Scripts\python scripts/concurrency.py
~~~

Install nonempty schema pe rukta hai. Agar browser se 01 success aur 02 block size fail hua, pehle rollback aur zero row counts verify karo. Sirf 02 ke liye repo root se neeche wali command use karo, phir manual 03 se continue karo.

~~~powershell
.venv\Scripts\python -c "import sys; sys.path.insert(0,'scripts'); from oracle_run import oracle,run,base; db=oracle(); run(db.cursor(),base/'02_seed.sql'); db.close()"
~~~

## Commit aur concurrency demo

Baseline evidence ke baad sirf disposable schema mein auto-commit off karo. Session A se neeche chalao. Q31, Q32 aur Q44 mein event 56 pe 1 entry, PKR 1000 aur 5 players expect karo. B se COMMIT se pehle old snapshot aur baad mein new values check karo.

~~~sql
BEGIN
 arena.confirm_registration(56,561,116,1000,'DEMO-561');
END;
/
COMMIT;
~~~

562 aur 563 ko bhi alag references DEMO-562, DEMO-563 ke saath commit karo. Ab A se 564 ko DEMO-564 se confirm karke commit hold karo. Independent B se 565 ko PENDING-565 ke saath confirm karo. B ko event lock pe wait karna chahiye. A commit kare to B mein Full rejection aur ROLLBACK expect karo. A rollback variant mein B success ho sakta hai. scripts/concurrency.py sirf two-session NOWAIT aur release check hai. Real last-slot race alag record karo. Fresh install ke bina 07 aur 08 is modified schema par repeat mat karo.

## Recovery aur optional features

- ORA-01017 par schema password, DPY connection timeout par exact DSN, TCPS aur network check karo. ORA-01031 ya ORA-01950 par grant/quota issue instructor ke saath resolve karo. ORA-00955 par existing object inspect karo. ORA-00001 duplicate, ORA-02291 missing parent, ORA-02290 domain violation hai. ORA-06550 ya ORA-04098 par user_errors se first line fix karo.
- optional/roles.sql sirf approved DBA lab mein role names free hon tab. Do separate test users ko DBA se respective roles assign karwao, dono logins se allowed view aur forbidden base table SELECT test karo. optional/summary.sql sirf MV privileges ke baad. Agar hosted schema restrict kare to instructor-approved Oracle lab demo lo. Support assume nahi ki gayi.
- Repeat check, verify aur queries safe hain. Install history ko overwrite nahi karta. Partial DDL failure mein user_objects review karke missing step resume karo. optional/reset_preview.sql sirf DROP text dikhata hai. Output automatically execute mat karo. Backup aur approval ke baad bhi pehle external FK dependencies check karo. Fresh personal test environment safer hai.
