# ArenaX 1.0 · store boundaries

Ashar's verified FreeSQL seed is the Oracle source. Agree on a stable snapshot window with Ashar before migration. The [Oracle handoff](../../HANDOFF_ASHAR.md) and [backend API plan](backend-api-contract.md) define the next integration gates.

Oracle owns every identity, official placement, confirmation, ledger and result. Store NUMBER(10) IDs as BSON int32 or int64, no ObjectId substitution. Dates use UTC. Application-generated references must be unique. Seed IDs are below 1,000,000. Use ax_id.NEXTVAL thereafter. Only approved integer PKR paisa crosses the money boundary (sum confirmed payments including historical receipts, before refunds). No floats, evidence binaries or password hashes in snapshots.

| Collection | Ownership and embedding | Reference and read pattern |
|---|---|---|
| match_telemetry | Embed per-game players because each series game has a bounded lineup and title-specific stats read together | Match, game ordinal and result revision identify the captured game. Player IDs must occur in those slots. Compound uniqueness plus player multikey and title/map indexes |
| dispute_evidence | One metadata record per file because uploads grow independently. Keep files in private storage | Reference case and uploader. Deduplicate per case and checksum. Fixture file refs are placeholders only |
| player_activity | Embed variable metadata for one append-only event | Player reference with descending time, avoid unbounded player arrays |
| tournament_snapshots | One versioned event header. Keep entries separate because counts and filtering change independently | Reference title and official event. Query by version and ID |
| registration_snapshots | Embed frozen player IDs as a bounded list and the confirmed receipt sum. Never embed the ledger | Reference event and competitor. Version and registration unique, version/event/status supports counts |

All other relationships in the FK catalog stay in Oracle. Resolve titles, sponsor ownership, game history, cases, officials and financial detail there. The MVP has no distributed transaction. Before accepting Mongo writes a future service must check the source IDs, event, version, roster, uploader permission and title-specific stat completeness. Do not aggregate different revisions as current standings. Q55–Q59 describe captured telemetry across records, with null K/D for zero deaths. Q52 requires case authorization before querying. Validate private files separately.

## Snapshot protocol

1. Run setup in a dedicated database. migrate.py reads headers, registrations, confirmed receipts and rosters in one Oracle read-only transaction. Integer conversion rejects fractional paisa. The v1 digest covers ordered transformed content including roster membership. Same content gives the same version. Changing a mirrored field produces a new immutable version.
2. Each bulk write uses version and logical ID with setOnInsert. After interruption rerun the same command. A partial version must remain unpublished. Verify exact documents, including absence of surplus rows, then run comparisons in the same read transaction. Existing mismatched records fail closed. Inspect the specific IDs, preserve evidence, then rebuild in a fresh database if needed. Keep the last successfully verified version as the reader parameter. A later verify with a saved version refuses changed source content. There is no automatic background publisher.
3. In database/migration/migrate.py, MATCHES and pipelines define the pairs. Compare sorted confirmed (event,registration) IDs, counts for events having confirmations, and gross paisa for events having positive confirmed receipts. Unlike Q31 and Q32 the grouped comparisons omit zero groups on both sides. Report both result lists and MATCH. Record actual version, engine versions, and duration. Successful sync requires all three matches and complete document equality. Failure logs record error type without credentials. A fresh extraction is needed after Oracle changes.
4. SQL is shorter for these authoritative joins. Mongo simplifies reading frozen lineups and precomputed gross. A selective version index can reduce reads, while full totals still scan the qualifying group. Compare plans and timings on identical data before claiming a winner. Immutable versions and multikey indexes cost writes and storage. Retain only approved versions after backup.
5. For integration, designate one schema and Mongo database. Export authorized synthetic data privately and test a restore on another machine. Rebuild empty environments from ordered scripts and migrate again. Never concatenate separate teams' live data or silently replace a snapshot.

## Joint verification on Ashar's PC

The first live synchronization passed. See the [integration report](live-verification.md) for the measured results and the private verification report that identifies the accepted snapshot version.

Ashar's machine hosts the live session. Use his existing verified schema and the dedicated local MongoDB database. The [joint command](../../database/mongodb/MONGODB_SETUP.md) opens three separate read-only Oracle transactions, releasing each with rollback. It checks the 56/229 baseline, confirms the 54 demo game revisions, titles, player lineups, dispute uploaders and activity references against Oracle, and pins the first digest for retry and verification. The occupied slot virtual column and nullable placements are outside the snapshot contract.

The initial phase can reuse an existing version. Retry must insert zero rows. Verification only reads both stores. Each phase records document equality and both engines' results for each pair, with query text, engine versions and client elapsed time. A changed source version stops the next phase before snapshot writes. A failed run may leave partial data, so require a successful joint exit with all three reports. Keep the matching version private with the reports. Use the original sync and verify commands for approved later datasets that differ from the baseline.
