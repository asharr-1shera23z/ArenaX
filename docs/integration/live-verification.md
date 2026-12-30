# Live database integration on Ashar's PC

The live joint run on 2026-12-30 UTC used the scripts merged at `bc2042b`. Oracle FreeSQL 23.26.4.0.0 supplied the authoritative data. MongoDB Community 9.0.9 served the local `arenax_dev` database. Both stores passed the database checks for application development.

## Local baseline

The MongoDB Windows service was running with automatic startup. The local ping succeeded and the target had no collections before setup. Compass 1.55.0 and Database Tools 100.20.1 were already present. WinGet installed mongosh 2.14.4. The existing private configuration already selected the intended database and loopback URI.

| Check | Observed result |
| --- | --- |
| Setup | Five collections with JSON Schema validators and 13 indexes including five default indexes |
| Seed | 54 telemetry, 54 dispute evidence and 54 player activity documents. Each retry matched 54 and inserted zero. Both snapshot collections started empty. |
| CRUD and validation | Draft insert, read, update and delete passed. All five validators rejected missing fields. Invalid player update returned 121 and duplicate ID returned 11000. |
| Q49–Q54 | 1, 6, 10, 1, 3 and 10 result rows respectively |
| Q55–Q60 | 90, 90, 90, 3, 18 and 54 groups respectively. All six aggregates matched independent Python calculations. |

## Live synchronization

Each phase extracted a consistent Oracle read-only snapshot. The runner checked all 54 fixture groups against the source and pinned the initial content version for both subsequent phases.

| Phase | Tournament snapshots | Registration snapshots | Elapsed |
| --- | --- | --- | ---: |
| Initial | 56 inserted, exact match | 229 inserted, exact match | 11.98 s |
| Retry | 56 matched, 0 inserted | 229 matched, 0 inserted | 12.29 s |
| Read-only verification | 56 exact matches | 229 exact matches | 11.82 s |

All three phases returned identical ordered results across engines for 224 confirmed tournament/registration ID pairs, 55 per-tournament confirmed counts and 54 tournament gross receipt totals in PKR paisa. The gross comparison includes confirmed payment history before refunds. Final MongoDB inventory totalled 447 documents across five collections.

The Oracle source comparison read every visible column and row in each of the 35 baseline tables before and after synchronization. Both reads exactly matched the existing 4,194-row finalization snapshot.

## Inspect or repeat

In Compass, connect to `mongodb://127.0.0.1:27017/` and expand `arenax_dev`. Use the version from the private verification report when filtering snapshots. A later approved source change requires a fresh successful synchronization before consumers select its version.

Private evidence from this run is under the ignored `evidence/` directory. Use `mongo-20261230T105813402382Z/` for setup, fixture retries, CRUD, execution plans, Q49–Q60 and the baseline summary. Use `joint-20261230T105830626792Z/` for `initial.json`, `retry.json` and `verify.json`. Each includes the version, result pairs and timings. The two Oracle comparison logs are `integration-oracle-before.txt` and `integration-oracle-after.txt`.

From the project root, the following read-only checks revalidate the recorded version and Oracle baseline. Run each command after the preceding one succeeds.

~~~powershell
$report = Get-Content -Raw evidence/joint-20261230T105830626792Z/verify.json | ConvertFrom-Json
.venv\Scripts\python.exe database/migration/migrate.py verify $report.version
.venv\Scripts\python.exe scripts/oracle_backup.py verify-source evidence/oracle-finalization-snapshot.json
~~~

For a full repeat including idempotent writes, follow the [MongoDB runner guide](../../database/mongodb/MONGODB_SETUP.md) and [snapshot protocol](contract.md). The installed shell on Ashar's PC is `$env:LOCALAPPDATA\Programs\mongosh\mongosh.exe`. Retain each new run's evidence separately.

The [API contract](backend-api-contract.md) is ready for review. The disposable Oracle restore, true before/after index plans, committed last-slot race, DBA-enabled two-reader authorization test and second-machine recovery drill remain pending.
