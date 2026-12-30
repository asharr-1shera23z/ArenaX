# Ashar · Oracle owner

The existing FreeSQL schema is installed and verified. Use the [Oracle guide](database/oracle/ORACLE_SETUP.md) for current checks and the [progress tracker](PROJECT_PROGRESS.md) for measured results.

Oracle finalization verified the existing 4,194 rows, documented all 48 live queries, captured the live hinted and unhinted plans and verified fixture restoration on SQLite. Follow [Oracle finalization](docs/oracle/ORACLE_FINALIZATION.md) for the private backup, the guarded Oracle restore, the committed race and role evidence. The last three require a disposable instance or DBA privileges. The [backend API plan](docs/integration/backend-api-contract.md) is ready for review after database parity.

1. Own all Oracle DDL, upgrades, deterministic seed, PL/SQL, privileges, storage, six report views, execution plans and SQL Q01–Q48. Keep the schema password and DSN in the private environment.
2. Rerun the read-only checks below from the repository root when new evidence is needed. Keep each capture separate from the original installation output.

~~~powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
.venv\Scripts\python.exe scripts/oracle_run.py verify
.venv\Scripts\python.exe scripts/oracle_run.py plan | Tee-Object -FilePath "evidence/plan-$stamp.txt"
.venv\Scripts\python.exe scripts/oracle_run.py queries --first 1 --last 48 | Tee-Object -FilePath "evidence/queries-$stamp.txt"
~~~

3. Use [query verification](docs/oracle/query-verification.md) for the 48 interpretations. Retain the private result logs and the plan comparison. On the disposable copy, capture the last-slot outcome and compare Q31, Q32 and Q44 after confirmation.
4. The [live integration report](docs/integration/live-verification.md) records the successful joint run and Oracle baseline comparisons on Ashar's PC. Coordinate a new stable snapshot window with Zarak when an approved source change requires another version. Follow the [contract](docs/integration/contract.md).
5. Capture the registration artifact for the [normalization workbook](docs/normalization/normalization.md). Verify a private backup and restore with Zarak.
