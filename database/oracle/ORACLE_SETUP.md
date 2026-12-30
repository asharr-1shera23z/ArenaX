# FreeSQL · Ashar

Ashar owns all Oracle objects, upgrades, evidence and SQL Q01–Q48. The existing schema has passed verification and rollback tests. Zarak uses this source for the joint MongoDB migration.

See [Oracle finalization](../../docs/oracle/ORACLE_FINALIZATION.md) for recorded live evidence, private backup and restoration, the disposable last-slot race and two-reader roles.

## Checks for the installed schema

Run from the repository root in PowerShell. Keep each run separate. Stop on a failed command. Placement, slot, integrity and lifecycle checks assume the fresh fixture state. Test transactions roll back their rows. Sequence values advance.

~~~powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
.venv\Scripts\python.exe scripts/oracle_run.py verify
.venv\Scripts\python.exe scripts/oracle_run.py storage
.venv\Scripts\python.exe scripts/oracle_run.py queries --first 1 --last 24 | Tee-Object -FilePath "evidence/q01-24-$stamp.txt"
.venv\Scripts\python.exe scripts/oracle_run.py queries --first 25 --last 48 | Tee-Object -FilePath "evidence/q25-48-$stamp.txt"
.venv\Scripts\python.exe scripts/oracle_run.py plan | Tee-Object -FilePath "evidence/plan-after-$stamp.txt"
.venv\Scripts\python.exe scripts/oracle_run.py placement-test
.venv\Scripts\python.exe scripts/oracle_run.py slot-test
.venv\Scripts\python.exe scripts/oracle_run.py test
.venv\Scripts\python.exe scripts/oracle_run.py lifecycle
.venv\Scripts\python.exe scripts/concurrency.py
~~~

The plan command explains the same COUNT query with a dedicated cursor and unique statement ID. Compare the access path and estimated cost with the original pre-index capture. A new run reflects current indexes.

## Connection and fresh installation

1. [FreeSQL](https://freesql.com/) kholo, Sign In se apna Oracle account use karo. Database version record karo. Navigator mein personal schema select karo. HR sample ya anonymous session pe DDL mat chalao.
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
| 7 | queries/Q01.sql through Q48.sql | Ashar Q01–Q48. Ek waqt pe ek SELECT. Bind prompt mein catalog ke sample values do. Prompt unavailable ho to Python route use karo |
| 8 | 07_tests.sql | Fresh seed mein errors, invalid objects aur violation queries empty hon. Negative tests handle ho kar block finish ho. Retirement preview ke baad rollback |
| 9 | 08_lifecycle.sql | Sirf test schema. Temporary clock shift ke saath four-team bracket, correction-free final aur payout rollback. Sequence numbers wapas nahi aate |

## Python alternative

Manual install aur auto install mein se ek choose karo. Empty personal schema par install 01–05 chalata hai. Large browser paste ya PL/SQL size issue se bachne ke liye ye route prefer karo. Seed ke individual statements ek connection se chalte hain, is liye remote network par waqt lag sakta hai. The runner captures plans on both sides of step 05. Save its output privately.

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

## Recover a failed placement seed

**Existing schema par placement failure ki recovery:** Agar `01_schema.sql` complete thi aur `02_seed.sql` ne Oracle's partially NULL unique key par fail kiya, same personal schema mein neeche recovery karein. Is sequence mein schema reinstall ki zarurat nahi. Parallel worksheet writes band rakhein.

~~~powershell
.venv\Scripts\python.exe scripts/oracle_run.py storage
.venv\Scripts\python.exe scripts/oracle_run.py migrate-placement
if ($LASTEXITCODE -ne 0) { throw 'Placement migration failed' }
.venv\Scripts\python.exe scripts/oracle_run.py resume | Tee-Object -FilePath evidence/oracle-resume.txt
if ($LASTEXITCODE -ne 0) { throw 'Oracle resume failed' }
.venv\Scripts\python.exe scripts/oracle_run.py placement-test
~~~

`migrate-placement` Oracle metadata mein REGISTRATIONS ke exact two-column unique constraint ko locate karta hai. Pehle conditional index create aur verify hota hai, phir legacy constraint drop hota hai. DDL implicit commit karta hai. Prize payout constraint aur uski three-column parent key preserve hoti hain. Command repeat karne par verified replacement ko recognize karta hai.

`resume` corrected index aur 35 empty tables verify karta hai. Phir 02 → 03 → 04, before-index plan, 05, after-index plan aur 06 run karta hai. Plans unavailable hon to Oracle ka reason log hota hai. Seed atomic hai. Runner har 100 statements par elapsed time aur quota report karta hai. Failure line number seed file mein exact statement locate karta hai. If a failure occurs after the seed commits, inspect the last completed step and continue with the first incomplete script in the worksheet. Resume refuses to reseed populated tables. Save `06_counts.sql` output and compare all expected counts. `placement-test` uses the seeded fixtures and rolls back its updates.

## Upgrade legacy match slots

For an older schema with the original slot constraint, run `.venv\Scripts\python.exe scripts/oracle_run.py migrate-slots` once in a dedicated session. Ashar’s live schema already has this upgrade. Fresh installations receive it through step 01. A legacy placement recovery also needs this step before lifecycle testing.

The migration adds an invisible virtual column and a unique occupied-slot key, validates the new winner foreign key and retires the legacy pair. It checks for dependent constraints, recompiles an invalidated ARENA body and supports retry after partial DDL. Run slot-test and verify afterwards. Two NULL slots are valid. A duplicate assigned entrant or a winner outside that match must fail.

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
