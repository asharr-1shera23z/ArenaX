# Ashar · Oracle owner

The existing FreeSQL schema is installed and verified. Use the [Oracle guide](database/oracle/ORACLE_SETUP.md) for current checks and the [progress tracker](PROJECT_PROGRESS.md) for measured results.

1. Own all Oracle DDL, upgrades, deterministic seed, PL/SQL, privileges, storage, six report views, execution plans and SQL Q01–Q48. Keep the schema password and DSN in the private environment.
2. Rerun the read-only checks below from the repository root when new evidence is needed. Keep each capture separate from the original installation output.

~~~powershell
$stamp = Get-Date -Format yyyyMMdd-HHmmss
.venv\Scripts\python.exe scripts/oracle_run.py verify
.venv\Scripts\python.exe scripts/oracle_run.py plan | Tee-Object -FilePath "evidence/plan-$stamp.txt"
.venv\Scripts\python.exe scripts/oracle_run.py queries --first 1 --last 48 | Tee-Object -FilePath "evidence/queries-$stamp.txt"
~~~

3. Record interpretations for all 48 results. Keep the original pre-index capture for comparison. Collect role permission evidence in an authorized environment. Reserve the committed event 56 and last-slot race for a disposable test copy. Compare Q31, Q32 and Q44 after confirmation.
4. Coordinate a stable snapshot window with Zarak. Provide the reviewed schema, dictionary, expected counts and IDs. Configure the Oracle side privately on the integration machine. Zarak leads the two sync runs and versioned comparisons using the [contract](docs/integration/contract.md).
5. Capture the registration artifact for the [normalization workbook](docs/normalization/normalization.md). Verify a private backup and restore with Zarak.
