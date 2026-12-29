# ArenaX · design, seed and schema 1.0

| Status | Scope | Basis |
|---|---|---|
| Generated | Requirements, 35-table schema, six views, triggers, ARENA package, indexes, optional DCL/MV, transaction tests, queries, Mongo scripts, migration, guides | See [README](README.md) and [file changes](docs/design/CHANGELOG.md) |
| Statically reviewed | Reference lifecycle, SQL object dependencies, query IDs and parameter names, seed categories, Mongo ownership and version protocol | Team sign-off still required |
| Executed successfully | tests/check.py with Oracle SQLGlot parsing of 48 retrievals and SQLite adaptations for schema, fixtures, queries, FK checks, score and progression assertions and comparison logic | Counts and nonempty example queries checked locally. No Oracle server involved |
| Executed successfully | tests/offline.py in offline Edge | Module selection, pan, zoom, fit, SVG download and PDF generation for ERD, EERD and schema |
| Executed successfully | Temporary local MongoDB Community 8.0.12 with mongosh 2.5.6 and PyMongo | Ping, five validator definitions, repeated setup and seeds, draft CRUD, duplicate and invalid writes, explain IXSCAN, Q49–60 |
| Executed successfully | tests/snapshot_test.py on isolated local MongoDB, translated SQLite input | Checked seeded player links and uploaders, repeated sync, three comparison paths and deliberate one-paisa drift detection. This does not certify FreeSQL |
| Failed | Initial personal connection preflight without private configuration, initial sandbox loopback and browser launch, initial fixture Q27, shell assertions and index check | Personal Oracle configuration still absent. Browser, local MongoDB, query and migration harness issues fixed and retested |
| Pending manual execution | Personal FreeSQL 00–08 including compilation, quota, seed load, grants, optional MV, DML and index study, two-session race, actual Oracle-to-Mongo sync and live comparisons | Use [setup](DATABASE_SETUP.md) and save private evidence |
| Pending manual execution | Team environment setup, two real source artifacts, instructor clarification, report screenshots, backup/restore, GUI and viva | [Compliance matrix](docs/requirements/compliance.md) |

## Release gate

Both owners must verify 1.0 on clean personal schemas, agree on contract and statuses, test a single integrated pair including event 56 and rollback, validate all live query results and reconcile observed artifacts. Address any grant, quota or driver restrictions. Base owner DML can bypass procedural checks. Service responsibilities, including refund ceilings, ticket capacity, wider conflicts, authenticated scope and evidence validation, are in [traceability](docs/requirements/traceability.md). No backend or frontend development started.
