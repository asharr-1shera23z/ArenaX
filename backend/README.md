# ArenaX FastAPI backend

Use the repository root on Ashar's PC. Keep the existing private `.env` and start the local MongoDB Windows service if it has stopped. The server connects to the configured Oracle FreeSQL and MongoDB environments using the existing names and credentials.

~~~powershell
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\backend\start.ps1
~~~

Open [Swagger](http://127.0.0.1:8000/docs) and check [database health](http://127.0.0.1:8000/api/v1/health). To stop a foreground server use Ctrl+C. Run the same script to restart. Set `-Port 8001` if another process uses port 8000. The API listens on loopback. The default permitted frontend origins are `http://localhost:5173` and `http://127.0.0.1:5173`. Set `ARENAX_ORIGINS` to a comma-separated list of approved origins in the private environment.

The background verification run wrote its process ID to `evidence/backend-server.pid`. To stop that server, use the saved PID and confirm it still belongs to this workspace's Python executable and the ArenaX Uvicorn command:

~~~powershell
$arenaPid = [int](Get-Content evidence/backend-server.pid)
$arenaApi = Get-CimInstance Win32_Process -Filter "ProcessId=$arenaPid"
if ($arenaApi.ExecutablePath -eq (Resolve-Path .venv\Scripts\python.exe).Path -and
    $arenaApi.CommandLine -like '*-m uvicorn backend.main:app*') {
    Stop-Process -Id $arenaPid
}
~~~

## Authentication and demo accounts

Signup creates a player, player role and solo competitor in one Oracle transaction. Login verifies Argon2id hashes. Sessions use opaque 256-bit random bearer tokens stored as hashes in process memory for one hour. Each protected request reloads the account and its roles from Oracle. Logout revokes the current token. Use one Uvicorn process for local sessions. Restarting the process signs everyone out.

All 150 original fixture users have null password hashes. The private owner CLI creates dedicated demo users to avoid altering them. This is an explicit, persistent Oracle write. Run it only when a demo identity is needed. Enter a distinct private password when prompted. Supported labels are `player`, `captain`, `organiser`, `referee-a`, `referee-b`, `reviewer`, `sponsor` and `admin`. Login uses `<label>@demo.arenax.invalid`. Activate a team under the captain account before using invitations.

~~~powershell
.venv\Scripts\python.exe -m backend.demo organiser
.venv\Scripts\python.exe -m backend.demo admin
~~~

Swagger login returns the bearer token. Paste its raw value into **Authorize**. Privileged identities can be provisioned by the local Oracle owner. An existing admin can delegate organiser, referee or sponsor access through the authenticated API.

## Live test commands

~~~powershell
.venv\Scripts\python.exe -m backend.tests.live
.venv\Scripts\python.exe -m backend.tests.workflows
.venv\Scripts\python.exe -m backend.tests.desks
.venv\Scripts\python.exe scripts/oracle_backup.py verify-source evidence/oracle-finalization-snapshot.json
~~~

Run the suites sequentially against the original fixture environment. They use a single rollback-only Oracle connection per suite and per-request savepoints. Controlled test writes consume sequence values. The desks suite uses a uniquely named disposable database on the local MongoDB instance, with the real validators and indexes, and removes its own test database after verification. All 60 retrievals execute against the actual configured stores. Avoid demo provisioning until baseline checks are complete.

See the [implementation summary](../docs/integration/backend-api-contract.md), [OpenAPI](../docs/integration/backend-openapi.json) and [frontend handoff](../docs/integration/frontend-handoff.md).
