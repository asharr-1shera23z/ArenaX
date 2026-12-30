# ArenaX web application

ArenaX runs Vite and FastAPI locally with Oracle FreeSQL and local MongoDB. Use Node 24, npm and the existing Python virtual environment. The frontend uses the FastAPI proxy under `/api/v1`. Database credentials remain in the existing server-side `.env`.

~~~powershell
.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
npm ci --prefix frontend
.\start-arenax.ps1 -Open
~~~

Open [ArenaX](http://127.0.0.1:5173/), [Swagger](http://127.0.0.1:8001/docs) and [health](http://127.0.0.1:8001/api/v1/health). Ctrl+C stops the foreground Vite process and the API process started by the script. Rerun the command to restart. The script reuses a healthy API already listening on the selected port. Choose different `-ApiPort` and `-WebPort` if required. A stopped Windows MongoDB service may require administrator rights to start. The configured database service and baseline stay in place.

The Vite proxy defaults to port 8000 for standalone `npm --prefix frontend run dev`. When serving the production build, configure the hosting reverse proxy to serve Vite assets, return `index.html` for frontend routes, and route `/api/v1` to FastAPI.

The initial background verification run stored process IDs in `evidence/fullstack-web.pid` and `evidence/fullstack-api.pid`. Stop just those processes from the repository root if they are still running:

~~~powershell
$processes = @(
    @{ File = 'evidence/fullstack-web.pid'; Pattern = '*node_modules/vite/bin/vite.js*--port 5173*' }
    @{ File = 'evidence/fullstack-api.pid'; Pattern = '*-m uvicorn backend.main:app*--port 8001*' }
)
foreach ($process in $processes) {
    if (Test-Path -LiteralPath $process.File) {
        $arenaProcessId = [int](Get-Content -LiteralPath $process.File)
        $running = Get-CimInstance Win32_Process -Filter "ProcessId=$arenaProcessId"
        if ($running.CommandLine -like $process.Pattern) { Stop-Process -Id $arenaProcessId }
    }
}
~~~

## Accounts and demo workflow

Use an existing private login or [provision a dedicated demo identity](../backend/README.md). The admin, organiser and player accounts each exercise distinct modules. Demo provisioning persists new rows and should follow baseline checks. The seed users have no passwords. Protected browser tests use ephemeral passwords in an uncommitted Oracle test connection.

1. On the public homepage, check the real totals. Switch to light theme and reload. Filter tournaments by game, format or status, then open a bracket, a match and the prize view.
2. Sign in as a player. Create and edit a draft team in My teams. Delete the unused draft. The team desk supports activation, invitations and ending memberships. An invited player accepts from the public team page.
3. Sign in as an organiser. Create a solo single-elimination event with capacity four and a PKR 1,000 fee. Configure a prize and publish. Apply from a different player account, then record the receipt from Event Studio. Inspect the updated capacity and gross receipts. Use a dedicated demonstration event for persistent actions.
4. After the registration deadline, seed the bracket. Assign distinct referees, check in entrants, record scores, submit and verify with two independent referees. An eligible entrant can file a case. Assign an independent reviewer in the Integrity desk. Finalize only after the window and then record the payout.
5. Sign in as an administrator. Demonstrate game or venue CRUD, Q01 and a MongoDB pipeline. Show filters, returned columns, rows, measured time and CSV export. Open the separate rollback demonstration and Integration screen.

## Checks

~~~powershell
npm --prefix frontend run types
npm --prefix frontend run lint
npm --prefix frontend run build
.venv\Scripts\python.exe -m frontend.tests.browser_smoke public
.venv\Scripts\python.exe -m frontend.tests.browser_smoke secure
.venv\Scripts\python.exe -m frontend.tests.browser_smoke receipt
~~~

Browser checks use Playwright and installed Edge. Install Python Playwright in the current virtual environment if absent. The public suite uses the normal Vite proxy and API. The protected suite forwards browser API requests to the real FastAPI app with an Oracle transaction override so fixture passwords and workflow writes are rolled back. MongoDB analytics use the configured store. Working database evidence and screenshots go under ignored `evidence/frontend/`.

See the [application architecture and page mapping](../docs/integration/application-web.md), [OpenAPI](../docs/integration/backend-openapi.json), [Query Center mapping](../docs/integration/backend-query-mapping.md) and [frontend-to-API handoff](../docs/integration/frontend-handoff.md).
