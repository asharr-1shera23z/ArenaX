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

Apne Oracle setup 01–06 aur baseline checks pehle complete karo. Same schema select karo jis ke results compare karne hain. .env ka database aur mongosh URI same hon. Oracle seed ko manually Mongo mein mirror mat karna.

~~~powershell
.venv\Scripts\python database/migration/migrate.py sync | Tee-Object evidence/sync.txt
.venv\Scripts\python database/migration/migrate.py sync
.venv\Scripts\python database/migration/migrate.py verify
~~~

Pehli output line ka v1- digest copy karke verify ke end pe argument do, jaise `verify v1-PASTE_FULL_DIGEST` mein full string replace karo. Dono runs ke beech writes freeze rakho. Expected baseline per version 56 event aur 229 entry documents hai. Har comparison mein Oracle list, Mongo list aur MATCH True check karo. Sirf verified version use karo. evidence/migration.log mein retry par inserted=0 expect karo. Agar Oracle badal gaya to new version sync karo aur fresh evidence lo. Failed run ko publish mat karo. [Protocol](../../docs/integration/contract.md) mein exact filtering aur recovery hai.

ECONNREFUSED par service/port, command not found par PATH, code 121 par BSON types aur required fields, 11000 par duplicate key inspect karo. Existing validator mismatch ho to backup aur contract review ke baghair collMod ya drop mat karo. Snapshot drift aaye to source IDs, amount paisa aur digest compare karo. Test evidence mein validation, CRUD, pipelines, explain, retry log aur teeno comparison screenshots rakho. Compass Export Collection se approved synthetic data JSON mein private submission copy ke liye export karo.
