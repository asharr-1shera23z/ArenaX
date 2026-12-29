# Zarak · Member B

1. [Root guide](DATABASE_SETUP.md) se venv aur private .env set karo. Apna FreeSQL account banao, [Oracle guide](database/oracle/ORACLE_SETUP.md) ke same ordered schema aur seed scripts use karo. Q25.sql se Q48.sql tak queries aur shared views ka actual output save karo.
2. [Mongo guide](database/mongodb/MONGODB_SETUP.md) ke mutabiq Community service, Compass aur mongosh install karo. 01_setup.js → 02_seed.js → 03_tests.js → 04_queries.js chalao. Q49–60, validation rejection aur explain ki screenshots lo.
3. Python ping ke baad database/migration/migrate.py sync do baar aur verify saved version se chalao. IDs, counts aur gross paisa teeno compare karo. [Contract](docs/integration/contract.md) follow karo. Apni live rows Ashar ke schema mein copy ya merge nahi karni.
4. Toornament match report capture karo. [Normalization workbook](docs/normalization/normalization.md) ke assumptions actual screen ke saath revise karo. Ashar ke saath final integration pair se same tests repeat karo. Private evidence aur restore copy dono machines pe verify karo.
5. [PR guide](PULL_REQUEST.md) ke staged changes aur status review karo. Commit aur push ke baad Ashar review kare. Backend aur React ka kaam is handoff mein shuru nahi hua.
