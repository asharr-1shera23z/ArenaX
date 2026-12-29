# ArenaX · database foundation 1.0

Ashar owns the full Oracle implementation and SQL Q01–Q48. Zarak owns MongoDB, Q49–Q60, aggregation, migration and cross-database verification. Use Ashar's existing FreeSQL schema as the source for the joint verification session.

## Verified on Oracle FreeSQL

Ashar completed the placement migration, atomic seed and installation of the ARENA package, triggers, views and indexes. Live follow-up checks verified the following results.

| Check | Result |
| --- | --- |
| Stored records | All 35 table counts match 06_counts.sql. The original columns of 4,194 rows matched by per-table SHA-256 before and after the slot migration and rollback tests. |
| Objects | 35 tables, 67 indexes, 8 triggers, 6 views, 1 sequence and ARENA package and body valid. No compiler errors or invalid objects. |
| Constraints | 35 primary keys, 23 unique constraints, 51 foreign keys and 171 checks enabled and validated. |
| Storage | 6.375 MiB allocated of 10 MiB, 3.625 MiB remaining. |
| Registration placement | Live regression passed for multiple NULL ranks, duplicate assigned rank rejection and cross-event reuse. |
| Match slots | Migrated occupied-slot key and validated replacement winner FK. Recompiled the invalidated ARENA body. Retry check passed. Two empty slots, duplicate entrant rejection, wrong-match rejection, valid winner and parent protection all passed. No orphan winners. |
| SQL | Q01–Q48 executed on Oracle with the runner's sample binds. All 48 returned rows. Private results include filters, counts and execute/fetch times. |
| Plans | After-index capture succeeded repeatedly with AX_CAPACITY index range scan, estimated cost 1, plan hash 4204059863. The earlier ORA-00900 did not reproduce in a fresh session. The updated runner isolates each capture and identifies the failing step. Original before-index evidence is outside the checked workspace. |
| Transactions | 07 integrity checks, 08 four-team bracket through settlement and rollback, and the two-session NOWAIT lock and release test passed. Test calls consume sequence values. |

### Actual seeded rows

| Relation | Rows | Relation | Rows | Relation | Rows |
| --- | ---: | --- | ---: | --- | ---: |
| users | 150 | roles | 5 | user_roles | 151 |
| players | 105 | organisers | 15 | referees | 15 |
| competitors | 125 | teams | 20 | roster_memberships | 100 |
| venues | 15 | game_titles | 15 | player_bans | 50 |
| tournaments | 56 | stages | 55 | registrations | 229 |
| registered_roster | 688 | payments | 221 | refunds | 54 |
| matches | 172 | match_participants | 344 | referee_assignments | 344 |
| match_games | 171 | match_results | 171 | game_history | 171 |
| incident_reports | 55 | disputes | 55 | dispute_decisions | 55 |
| sponsors | 15 | sponsor_users | 15 | sponsorships | 54 |
| tickets | 116 | prize_allocations | 55 | prize_payouts | 50 |
| audit_events | 170 | bracket_links | 112 | | |

## Other verification

- Translated SQLite fixtures, 48 parsed retrievals, placement and slot regressions, FK checks, comparisons and links passed. Offline Edge verified regenerated ERD, EERD and schema controls and exports.
- Earlier isolated MongoDB Community 8.0.12 checks covered five validators, repeated seeds, draft CRUD, invalid writes, index explain and Q49–Q60. Snapshot retry and drift checks used translated fixture input.
- Keep live evidence under ignored `evidence/`. See [Oracle setup](database/oracle/ORACLE_SETUP.md) for repeat commands and [the integration contract](docs/integration/contract.md) for comparison semantics.

## Pending

- Ashar records SQL interpretations, compares the original before-plan capture with the saved after-plan, and arranges two-role evidence. Optional materialized views require privileges. Run the committed event 56 demo and actual last-slot race on a disposable copy.
- Zarak runs the MongoDB suite in the designated environment and leads versioned sync, repeat sync and three real Oracle-to-MongoDB comparisons with Ashar.
- Both collect the two source artifacts, confirm instructor guidance, review the contract and test backup/restore. Application work follows database acceptance. See [compliance](docs/requirements/compliance.md) and [traceability](docs/requirements/traceability.md) for remaining requirements.
