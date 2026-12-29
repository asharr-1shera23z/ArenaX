# ArenaX database 1.0 · dono members

PowerShell main repo root se kaam karo. Pehle branch GitHub par push honi chahiye. Agar local edits hain to unko pehle review aur save karo.

~~~powershell
Set-Location D:\ArenaX
git status -sb
git fetch origin
git switch feature/database-implementation
git pull --ff-only origin feature/database-implementation
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
git check-ignore .env
~~~

Apna ORACLE_USER, ORACLE_PASSWORD aur ORACLE_DSN FreeSQL ke connection panel se lo. Values ko single quotes mein likh sakte ho. MONGODB_URI local default mongodb://127.0.0.1:27017/ aur MONGODB_DATABASE arenax_dev rakho. .env private hai, dono members apni alag file banayen. Agar purani MONGO_URI ya MONGO_DB keys hain to unhein naye naam do. Real passwords, wallet, signed link ya screenshots Git mein mat daalna.

1. Dono [Oracle guide](database/oracle/ORACLE_SETUP.md) follow karo. Personal schema alag hoga, version aur IDs same honge.
2. Zarak [Mongo guide](database/mongodb/MONGODB_SETUP.md) se local database bana kar original Oracle data migrate kare.
3. Integration ke liye ek verified schema aur ek Mongo database select karo. Pehle baseline sync, phir workflow changes aur dobara sync. Git sirf files sync karta hai. Apni live rows ko Git merge se combine karne ki koshish mat karo.
4. Har run ka version, machine, date, query ID, filters, actual rows, time aur interpretation evidence/ mein privately save karo. Credentials crop karo. Do private backups rakho. Fresh machine par restore aur repeat demo karo.

### Offline checks

~~~powershell
.venv\Scripts\python -m pip install sqlglot==30.41.0 playwright==1.66.1
.venv\Scripts\python tests/check.py
.venv\Scripts\python tests/offline.py
~~~

Pehla check SQL ko SQLite test dialect mein translate karta hai. Doosra installed Edge use karta hai. In se Oracle compile prove nahi hota. Fixture revise karni ho to scripts/seed.py aur diagrams regenerate karne hon to scripts/design.py isi Python se chalao aur diff review karo.
