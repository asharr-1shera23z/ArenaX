# Zarak · MongoDB and verification owner

Ashar owns the complete Oracle implementation and Q01–Q48. Use Ashar's verified FreeSQL schema as the shared source. Your local setup needs MongoDB only.

1. Follow the [MongoDB guide](database/mongodb/MONGODB_SETUP.md) to create the five collections, load the document fixtures, run CRUD and validation checks, and execute Q49–Q60 including aggregations. Record filters, results, timing, interpretations and index explain evidence privately.
2. Review [the Oracle schema](database/oracle/01_schema.sql), [data dictionary](docs/design/data_dictionary.md) and [integration contract](docs/integration/contract.md). Unplaced registrations share a tournament. The virtual occupied_match_id is internal to Oracle. Match slots retain the public match_id, slot_no and registration_id. Winner references are scoped to an occupied slot.
3. Lead migration and cross-database verification on the integration machine with Ashar. Ashar configures Oracle privately. Configure the selected MongoDB database there and agree on a stable source window. Run sync twice, retain the returned version and verify it. Expect 56 tournament and 229 registration snapshots on the verified baseline. Compare confirmed IDs, counts and gross paisa. Record exact document equality, all three MATCH results, and zero extra inserts on the second sync.
4. Capture the match report artifact for the [normalization workbook](docs/normalization/normalization.md). Verify restore on a second machine and repeat comparisons after any approved source change.
