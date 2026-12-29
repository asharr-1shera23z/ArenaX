# Ashar · Member A

Zarak ki session se common files ban gayi hain. Ab Oracle schema, migrations, competition, finance aur Q01–24 tum review karo.

1. Branch push ke baad [DATABASE_SETUP](DATABASE_SETUP.md) se fetch, switch, pull, venv aur private .env banao. [Oracle guide](database/oracle/ORACLE_SETUP.md) mein sign-in, personal schema, worksheet mode, DSN aur exact commands hain.
2. Fresh FreeSQL pe 00_check → 01_schema → 02_seed → 03_rules → 04_views → optional/plan → 05_indexes → plan again → 06_counts. 07_tests aur 08_lifecycle rollback ke saath chalao. user_errors empty verify karo. Q01.sql se Q24.sql tak har query ka output, filters aur ek line interpretation save karo.
3. Event 56 TEAM, four slots aur PKR 1000 wali commit aur last-slot demo sirf disposable copy pe karo. Q31, Q32, Q44 Zarak se verify karwao. Permissions aur MV optional scripts alag hain. Do database roles ka rubric proof zaroor arrange karo.
4. Toornament registration artifact collect karo aur [normalization](docs/normalization/normalization.md) update karo. Same seed IDs aur integration owner Zarak se agree karo. Password share mat karo.
5. Reviewed PR merge hone ke baad clean working tree pe ye exact commands chalao.

~~~powershell
Set-Location D:\ArenaX
git status -sb
git fetch origin
git switch main
git pull --ff-only origin main
.venv\Scripts\python -m pip install -r requirements.txt
~~~

Agar .venv missing hai to pehle root setup follow karo. Git pull database migrate nahi karta. Existing schema pe blind reinstall mat karna.
