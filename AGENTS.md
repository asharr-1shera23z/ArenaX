# ArenaX database contract 1.0

Read PROJECT_PROGRESS.md, docs/requirements/compliance.md, the original instructor brief, docs/references/ArenaX_Chen_EERD_Final.html and ArenaX_Codex_Handoff.md before revising the database. The original specification defines Q01–Q60. Preserve the references. See docs/design/CHANGELOG.md for replacements.

Ashar reviews Oracle DDL, transaction rules, migrations and Q01–24. Zarak reviews Mongo, synchronization, comparisons and Q25–60. Both must approve changes to IDs, names, status domains, versions, amounts or evidence semantics. Keep schema, deterministic seed, diagrams, Python and queries consistent. Regenerate with scripts/seed.py and scripts/design.py, then run the checks in DATABASE_SETUP.md. Review every generated diff.

Never store private .env, wallets, passwords or evidence in Git. Never reset a live schema as part of setup. Mark translated tests separately from execution on the target engine. Keep application work out of this phase. See PROJECT_PROGRESS.md for remaining gates.
