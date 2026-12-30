# MongoDB Community on Windows

Zarak owns the five MongoDB collections, Q49–Q60 and synchronization. Ashar owns Oracle and Q01–Q48. The two developers use Ashar's existing FreeSQL schema for the joint session.

## Start here on Zarak's laptop

1. Open the signed `D:\MongoDB\Compass\MongoDBCompass.exe`. Select Add new connection, enter `mongodb://127.0.0.1:27017/` and click Connect. Expand **arenax_dev**. The similarly named restore database is a separate test copy.
2. In match_telemetry, use the Documents filter `{"match_id":11,"game_no":1}`. Expand players to inspect the lineup. Check Validation for the required fields and Indexes for the match, game and revision key. In registration_snapshots the list stays empty until migration.
3. In PowerShell run from the repository root. These paths are for Zarak's D: installation. For another computer use its repository root and the full path to its own mongosh executable. If installed on PATH, use `$shell = 'mongosh'`.

~~~powershell
Set-Location D:\ArenaX
$shell = 'D:\MongoDB\mongosh-2.14.4-win32-x64\bin\mongosh.exe'
$uri = 'mongodb://127.0.0.1:27017/arenax_dev'
Get-Service MongoDB
& $shell --version
& $shell $uri --quiet --norc --eval 'printjson(db.runCommand({ping:1}))'
~~~

On a fresh Windows machine install [Community Server](https://www.mongodb.com/docs/manual/administration/install-community-windows/) as a local Windows service. Use [Compass](https://www.mongodb.com/try/download/compass), [mongosh](https://www.mongodb.com/try/download/shell) and [Database Tools](https://www.mongodb.com/try/download/database-tools) from the official Windows downloads. Extract ZIP packages to separate folders. If the service is stopped, run `Start-Service MongoDB` from an administrator terminal. Keep the server bound to localhost.

## Configure Python

On a fresh checkout run the commands below. If .env already exists, edit only the two MongoDB lines. Keep Ashar's private settings in place on his machine.

~~~powershell
if (!(Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
git check-ignore .env
notepad .env
~~~

~~~dotenv
MONGODB_URI=mongodb://127.0.0.1:27017/
MONGODB_DATABASE=arenax_dev
~~~

## Run the local baseline and capture evidence

Use a dedicated development database. Setup creates the collections on first use and stops on an incompatible validator. Check any existing data before adding the fixtures. A rerun preserves existing fixture IDs. If you changed a fixture, inspect differences manually.

~~~powershell
.venv\Scripts\python scripts/test_mongodb_connection.py
.venv\Scripts\python database/mongodb/run_local.py --shell $shell
if ($LASTEXITCODE -ne 0) { throw 'Check the first failed MongoDB step' }
~~~

The runner prints a new private `evidence/mongo-<UTC>` directory. It calls these scripts in order. To inspect a single stage, run `& $shell $uri --quiet --norc --file database/mongodb/04_queries.js` and substitute the relevant filename.

| Script | What to inspect |
| --- | --- |
| 01_setup.js | Five validators, 13 indexes including the five default _id indexes. Repeats setup for compatibility. |
| 02_seed.js | Synthetic telemetry, cases and activity only. Each collection has 54 seed IDs. Retry should match 54 and insert zero per collection. |
| 03_tests.js | Draft insert, lookup, edit and delete. Invalid player and missing fields return 121. Duplicate ID returns 11000. Compare the full hinted execution plans for player 1. |
| 04_queries.js | One JSON line per query with parameter object, fetched rows, count and elapsed client milliseconds. Q49–Q54 use find. Q55–Q60 use aggregation. |
| summary.json | Written after checks pass, including independent Python recomputation of six aggregates. |

Use the saved JSON lines to select a report, for example:

~~~powershell
$run = Get-ChildItem evidence -Directory -Filter 'mongo-*' | Where-Object {Test-Path (Join-Path $_.FullName 'summary.json')} | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-Content (Join-Path $run.FullName '04_queries.jsonl') | ConvertFrom-Json | Where-Object query -eq 'Q58' | ConvertTo-Json -Depth 12
~~~

### How to interpret the baseline

| Query | Meaning |
| --- | --- |
| Q49 | Match 11, game 1, newest captured revision first. |
| Q50 | Player 1's individual stat lines, with team members filtered out. |
| Q51 | Recent Valorant games on Ascent, limited to ten. |
| Q52 | Evidence metadata for case 1 with the private file reference excluded. |
| Q53 | Player 1's activity between the inclusive start and exclusive end in UTC. |
| Q54 | Ten most recent fixture games, omitting player arrays. |
| Q55 | Total kills per Valorant player, highest first. |
| Q56 | Total kills divided by total deaths per player. A zero denominator yields null. |
| Q57 | Average assists across each player's captured Valorant games. |
| Q58 | Number of games on each map within its title. |
| Q59 | Tekken rounds won grouped by player and character. |
| Q60 | Number of evidence files by case and type. |

The queries describe captured observations. Official verdicts and payments stay in Oracle. Client timings include cursor creation and fetch. Explain uses the same filter with an explicit index hint and a forced collection scan to illustrate the effect of the player index. Small-fixture timing does not predict production latency.

## Joint session on Ashar's machine

1. Use the reviewed branch, or main after merge. Keep Ashar's existing FreeSQL configuration private. Confirm he is connected to the approved 35-table schema. Skip installation and seeding of Oracle entirely.
2. Run the **MongoDB** local baseline above on that machine in its own dedicated arenax_dev. Use the same fixture scripts from Git. Agree on a stable window with no source or destination edits. Confirm 56 tournaments and 229 registrations are expected. If another dataset is approved, review the [contract](../../docs/integration/contract.md) before using a different baseline.
3. Ashar runs the private Oracle probe. Zarak runs the joint comparison. Both can inspect the evidence locally.

~~~powershell
.venv\Scripts\python scripts/test_oracle_connection.py
if ($LASTEXITCODE -ne 0) { throw 'Ask Ashar to verify the existing private connection' }
.venv\Scripts\python scripts/test_mongodb_connection.py
if ($LASTEXITCODE -ne 0) { throw 'Check MongoDB' }
.venv\Scripts\python database/migration/migrate.py joint
if ($LASTEXITCODE -ne 0) { throw 'Joint comparison incomplete' }
~~~

4. Open the printed `evidence/joint-<UTC>` folder. Look at initial.json, retry.json and verify.json. Require one identical version, exact documents in both collections, zero inserts on retry, and three matching result pairs in every file. Archive these privately along with migration.log. In Compass filter the snapshots by the exact saved version. Previous versions may coexist.
5. Recheck an existing version with `.venv\Scripts\python database/migration/migrate.py verify v1-REPLACE_WITH_SAVED_DIGEST`. If the source changed, agree on a fresh window before running joint again. Leave failed versions unpublished. Back up both stores separately.

## Backup and restore rehearsal

Pause writers. Keep the archive private. In PowerShell set the tool directory and local URI for this computer. Restore into a new name. The commands use a unique suffix and never overwrite the active database.

~~~powershell
$toolsDir = 'D:\MongoDB\mongodb-database-tools-windows-x86_64-100.20.1\bin'
$uri = 'mongodb://127.0.0.1:27017/arenax_dev'
$stamp = Get-Date -Format yyyyMMddHHmmss
$archive = "evidence/arenax-$stamp.archive.gz"
$restore = "arenax_restore_$stamp"
& "$toolsDir\mongodump.exe" --uri=$uri --gzip --archive=$archive
if ($LASTEXITCODE -ne 0) { throw 'Backup failed' }
Get-FileHash -LiteralPath $archive
& "$toolsDir\mongorestore.exe" --uri='mongodb://127.0.0.1:27017/' --gzip --archive=$archive --nsFrom='arenax_dev.*' --nsTo="$restore.*" --stopOnError
if ($LASTEXITCODE -ne 0) { throw 'Restore failed' }
.venv\Scripts\python database/mongodb/verify_restore.py $restore
if ($LASTEXITCODE -ne 0) { throw 'Restored data or metadata differs' }
~~~

For the second-machine drill copy the approved archive privately and compare its SHA-256 with the original. Set $archive to that copy, select a fresh $restore name and repeat only the restore and comparison steps. Compare with a matching independently prepared baseline there. For post-migration backups, recheck the saved snapshot version against Oracle as well.

For connection refused, check the service and port. For missing commands use full executable paths. For code 121 inspect required fields and BSON types. For 11000 inspect the corresponding unique key. Inspect a validator mismatch before changing anything. Keep all credentials and captured outputs outside Git.
