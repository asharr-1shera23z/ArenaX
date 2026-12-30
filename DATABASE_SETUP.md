# ArenaX database setup

Use the repository root in PowerShell. Ashar owns Oracle and Q01–Q48. Zarak owns MongoDB and Q49–Q60, aggregation, migration and cross-database verification. The shared Oracle source is already installed on Ashar's FreeSQL account.

## Local Python setup

Ashar's integration PC has both connections configured. The [live verification report](docs/integration/live-verification.md) records the installed tool versions, read-only repeat commands and verified snapshot counts.

~~~powershell
git status -sb
if (!(Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
git check-ignore .env
~~~

- **Ashar** maintains ORACLE_USER, ORACLE_PASSWORD and ORACLE_DSN privately. Start with the [verified schema checks](database/oracle/ORACLE_SETUP.md). Use install only when provisioning a fresh empty environment.
- **Zarak** sets MONGODB_URI and MONGODB_DATABASE in his private environment. Oracle settings can stay empty for local MongoDB work. Follow the [MongoDB guide](database/mongodb/MONGODB_SETUP.md).
- **Joint migration** runs on an integration machine with both connections. Ashar configures Oracle there and Zarak configures MongoDB. Freeze source writes while Zarak performs sync, repeat sync, and version verification using the [integration contract](docs/integration/contract.md).
- Store credentials, wallets, evidence and backups privately. Record date, version, query ID, filters, rows, elapsed time and interpretation. Keep two private copies and verify restoration on another machine.

### Offline checks

~~~powershell
.venv\Scripts\python -m pip install sqlglot==30.41.0 playwright==1.66.1
.venv\Scripts\python tests/check.py
.venv\Scripts\python tests/offline.py
~~~

Pehla check SQL ko SQLite test dialect mein translate karta hai. Doosra installed Edge use karta hai. In se Oracle compile prove nahi hota. Fixture revise karni ho to scripts/seed.py aur diagrams regenerate karne hon to scripts/design.py isi Python se chalao aur diff review karo.
