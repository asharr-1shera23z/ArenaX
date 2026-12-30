# Zarak · MongoDB and verification owner

Zarak owns MongoDB, Q49–Q60, migration and cross-store checks. Ashar owns the entire Oracle installation, schema and Q01–Q48.

## Completed locally

- MongoDB Community 9.0.9 runs automatically on localhost using D:\MongoDB\data. The D: Compass app connected. mongosh 2.14.4 and Database Tools 100.20.1 run by full path.
- Python ping, collection setup, all validators, indexes, fixture retry, draft CRUD, duplicate rejection and Q49–Q60 passed. The six aggregate results matched independent recomputation.
- The private backup restored into a fresh local database. Documents, index definitions and collection options matched. The two versioned snapshot collections await the shared source.
- A fixture-only test on a separate MongoDB port covered the joint runner, version changes, retry, three comparisons and drift. Live FreeSQL verification requires Ashar's machine.

## Integration on Ashar's PC

The live run passed all three phases and all three comparisons. Use the [integration report](docs/integration/live-verification.md) for the accepted run, document counts and evidence locations. For a later joint run, use the following procedure.

1. Follow [the English setup and evidence guide](database/mongodb/MONGODB_SETUP.md). Use the same reviewed commit on Ashar's machine. Configure the local MongoDB database there and let Ashar retain his existing private Oracle connection.
2. Pause writes and run `.venv\Scripts\python database/migration/migrate.py joint`. Review the [contract](docs/integration/contract.md) and require three successful phases, a stable version, zero retry inserts and all three matches. Save the evidence privately.
3. Record both engine versions, the snapshot version, filters, timing and actual comparison outcomes. Repeat the restore drill on a second machine. Capture the match report artifact for the [normalization workbook](docs/normalization/normalization.md).
4. Update [progress](PROJECT_PROGRESS.md) only after the live checks. Git synchronizes the scripts. Each computer has its own database files.
