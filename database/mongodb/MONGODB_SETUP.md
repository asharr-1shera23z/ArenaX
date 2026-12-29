# MongoDB local · Zarak

1. [Windows Community Server guide](https://www.mongodb.com/docs/manual/tutorial/install-mongodb-on-windows/) se supported x64 MSI download karo. Complete installation mein MongoDB as a Service choose karo. Default local binding rakho. Compass option ya [Compass installer](https://www.mongodb.com/try/download/compass) use karo. [mongosh](https://www.mongodb.com/try/download/shell) ka separate installer use karo aur PATH enable karo.
2. New PowerShell mein mongosh --version aur Get-Service MongoDB check karo. Stopped ho to administrator PowerShell se Start-Service MongoDB. Service ka naam custom ho to Services app mein actual naam dekho. Local port internet par expose mat karna.
3. Compass mein New Connection → mongodb://127.0.0.1:27017/ → Connect. Fresh arenax_dev use karo. First script pe collections ke saath database create hoga. Blank collection manually create karne se validator conflict aa sakta hai.
4. [Root Python steps](../../DATABASE_SETUP.md) complete karo. Repo root mein commands order se chalao. Har command ke baad errors check karo.

~~~powershell
$uri='mongodb://127.0.0.1:27017/arenax_dev'
.venv\Scripts\python scripts/test_mongodb_connection.py
mongosh $uri --file database/mongodb/01_setup.js
mongosh $uri --file database/mongodb/02_seed.js
mongosh $uri --file database/mongodb/03_tests.js
mongosh $uri --file database/mongodb/04_queries.js > evidence/mongo-queries.txt
mongosh $uri --eval 'printjson(db.getCollectionNames()); printjson(db.match_telemetry.getIndexes()); print(db.match_telemetry.countDocuments())'
~~~

Ping pe ok 1, Compass refresh pe five collections aur baseline mein 54 telemetry docs expect karo. Validation aur Indexes tabs kholo. 03 draft insert, find, update, invalid write aur delete test karta hai. Explain output mein executionStats, keys examined aur documents examined save karo. 04 ke top pe p filters hain. Q49–54 find aur Q55–60 pipelines hain. Snapshots initial seed mein empty hain.

## Actual Oracle migration

Zarak owns the migration and all three comparisons. Use the integration machine with Ashar's verified FreeSQL connection. Ashar enters his own Oracle settings privately there. Zarak configures the selected MongoDB database, checks the shell and Python target the same database, then runs these commands during an agreed stable snapshot window.

~~~powershell
.venv\Scripts\python database/migration/migrate.py sync | Tee-Object evidence/sync.txt
if ($LASTEXITCODE -ne 0) { throw 'Snapshot sync failed' }
$version = Get-Content evidence/sync.txt -TotalCount 1
if ($version -notmatch '^v1-[0-9a-f]{64}$') { throw 'Check the first sync output' }
.venv\Scripts\python database/migration/migrate.py sync
if ($LASTEXITCODE -ne 0) { throw 'Snapshot retry failed' }
.venv\Scripts\python database/migration/migrate.py verify $version
~~~

Dono runs ke beech writes freeze rakho. Expected baseline per version 56 event aur 229 entry documents hai. Har comparison mein Oracle list, Mongo list aur MATCH True check karo. Sirf verified version use karo. evidence/migration.log mein retry par inserted=0 expect karo. Agar Oracle badal gaya to new version sync karo aur fresh evidence lo. Failed run ko publish mat karo. [Protocol](../../docs/integration/contract.md) mein exact filtering aur recovery hai.

ECONNREFUSED par service/port, command not found par PATH, code 121 par BSON types aur required fields, 11000 par duplicate key inspect karo. Existing validator mismatch ho to backup aur contract review ke baghair collMod ya drop mat karo. Snapshot drift aaye to source IDs, amount paisa aur digest compare karo. Test evidence mein validation, CRUD, pipelines, explain, retry log aur teeno comparison screenshots rakho. Compass Export Collection se approved synthetic data JSON mein private submission copy ke liye export karo.
