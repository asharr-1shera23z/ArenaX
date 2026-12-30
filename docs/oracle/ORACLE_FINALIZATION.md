# Oracle finalization and restoration

Ashar owns the verified Oracle FreeSQL schema and Q01–Q48. It contains 4,194 seeded rows across 35 tables and occupies 6.375 of 10 MiB. The slot and placement fixes are included in `main`. Zarak uses that schema for joint MongoDB verification.

## Working schema evidence

Run from the repository root in PowerShell with Ashar's private connection configured. These commands capture results and avoid schema changes. Choose a new filename for each evidence run.

~~~powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
.venv\Scripts\python.exe scripts/oracle_run.py verify
.venv\Scripts\python.exe scripts/oracle_roles.py audit | Tee-Object "evidence/oracle-roles-$stamp.txt"
.venv\Scripts\python.exe scripts/oracle_run.py plan-compare | Tee-Object "evidence/oracle-plans-$stamp.txt"
.venv\Scripts\python.exe scripts/oracle_run.py queries --first 1 --last 48 | Tee-Object "evidence/oracle-q01-48-$stamp.txt"
~~~

- The two live plans for confirmed registrations in event 1 had estimates of four candidate rows. With `NO_INDEX(r AX_CAPACITY)`, Oracle used the tournament/competitor unique index and visited `REGISTRATIONS` to check status. Plan hash 617139424, cost 3. The normal plan used the covering `AX_CAPACITY` range scan to check both filters. Plan hash 4204059863, cost 1. These are optimizer estimates. The original pre-DDL result, if available, is separate evidence. The current comparison uses the same seeded schema and a query hint to exclude one index. [Oracle optimizer hints and NO_INDEX](https://docs.oracle.com/en/database/oracle/oracle-database/23/sqlrf/Comments.html).
- The owner had CREATE SESSION and CREATE TABLE. CREATE ROLE, CREATE USER and GRANT ANY ROLE were absent and there were zero outbound grants on the three test views. Two-reader role proof requires a DBA-enabled instance. [Oracle FreeSQL personal schemas](https://www.oracle.com/database/technologies/oracle-free-sql/).
- Full live outputs and query interpretations are indexed in [query verification](query-verification.md). SQL examples and SQL concepts also remain in the [query catalog](../query_catalog.md).

## Backup the working seed

~~~powershell
$backup = "evidence/oracle-fixture-$(Get-Date -Format yyyyMMdd-HHmmss).json"
.venv\Scripts\python.exe scripts/oracle_backup.py export $backup
.venv\Scripts\python.exe scripts/oracle_backup.py verify-source $backup
.venv\Scripts\python.exe scripts/oracle_backup.py verify-rebuild $backup
~~~

The export reads all 35 tables in a single read-only transaction. It records the visible rows, column names and data types plus hashes for the matching schema and seed scripts. UTC timestamps and decimals are normalized for comparison. Derived invisible columns are reconstructed by the DDL. This workflow restores the deterministic ArenaX fixture. For later live changes that differ from the fixture, retain a supported Oracle logical export with database metadata and sequence state, then test its restore with a DBA. Keep two private copies of the fixture snapshot and the matching Git revision. The JSON can contain private rows. Keep it in ignored storage.

The current snapshot matched all 4,194 rows of a clean SQLite reconstruction of the same SQL fixture. The translated rebuild verified constraints supported by that harness and all 48 queries. An Oracle restore remains pending.

## Disposable Oracle restore and committed race

Obtain a separate, empty Oracle owner on a disposable instance or in a separate Oracle account. Keep the primary `.env` pointed at the working database. In the repo root create the ignored `.env.oracle-disposable` with separate credentials.

~~~dotenv
DISPOSABLE_ORACLE=YES
ORACLE_USER=
ORACLE_PASSWORD=
ORACLE_DSN=
~~~

Select the verified private backup in `$backup`, then run the restore and check the exit code before continuing.

~~~powershell
.venv\Scripts\python.exe scripts/oracle_backup.py restore-disposable $backup | Tee-Object 'evidence/oracle-disposable-restore.txt'
if ($LASTEXITCODE -ne 0) { throw 'Restore verification failed' }
.venv\Scripts\python.exe scripts/oracle_last_slot.py | Tee-Object 'evidence/oracle-last-slot.txt'
if ($LASTEXITCODE -ne 0) { throw 'Last-slot test failed' }
~~~

The restore refuses an existing schema or the working owner. It installs the canonical fixture, compares every visible row with the backup and captures a true before/after plan across index creation where supported. Keep its evidence before running the race. The race commits the first three confirmations in the disposable schema, then tries two confirmations for the fourth slot in separate sessions. Session B must observe the row lock, wait during A's transaction, and receive the Full rejection after A commits. Expected final result is four confirmed entries, one pending entry, PKR 4,000 gross and 20 roster rows. Successful test state persists in the disposable instance, so use a newly restored copy for another race. Tests on FreeSQL already verified lock acquisition and release with rollback. The committed race is pending.

## Two-reader authorization proof

Use a DBA-enabled disposable instance after restore and before or independently of the race. A DBA creates two fresh reader users with CREATE SESSION. The DBA creates `AX_SPECTATOR` and `AX_FINANCE` and grants each reader its designated role. The disposable schema owner runs the view grants and revoke in [roles.sql](../../database/oracle/optional/roles.sql). If the roles already exist, run only the GRANT/REVOKE statements after checking that their scope is limited to the disposable instance. Keep the users free of broader read grants.

Configure the ignored `.env.oracle-readers` using credentials for the two readers and the disposable owner name.

~~~dotenv
ORACLE_DSN=
ORACLE_OWNER=
SPECTATOR_USER=
SPECTATOR_PASSWORD=
FINANCE_USER=
FINANCE_PASSWORD=
~~~

~~~powershell
.venv\Scripts\python.exe scripts/oracle_roles.py verify-readers | Tee-Object 'evidence/oracle-reader-roles.txt'
~~~

Expected evidence is spectator access to the public results view, finance access to revenue and pending payouts, denied access to the other role's views, denied base-table access, and denied finance access to the revoked team history view. The script reports actual row counts or Oracle denial codes. Keep the proof pending until the two reader logins pass.
