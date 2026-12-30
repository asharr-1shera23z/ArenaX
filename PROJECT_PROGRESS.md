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

## Zarak's local MongoDB verification

Branch `feature/zarak-mongodb` started from PR #2 (68fadb3). On Zarak's machine MongoDB Community 9.0.9 served `arenax_dev` on localhost using D:\MongoDB\data. Compass 1.55.0 launched from D: and the server recorded Compass connections. PyMongo 4.20.3 ping succeeded.

| Check | Executed locally |
| --- | --- |
| Setup | mongosh 2.14.4 created five validated collections and 13 indexes including five default indexes. Telemetry, dispute evidence and activity each contain 54 synthetic documents. Both snapshot collections are empty. Repeat seed matched 54 rows per populated collection and inserted zero. |
| Integrity | Draft CRUD passed. All five collections rejected missing required fields. Invalid player update returned 121 and duplicate ID returned 11000. |
| Retrieval | Q49–Q54 returned 1, 6, 10, 1, 3 and 10 rows. Q55–Q60 returned 90, 90, 90, 3, 18 and 54 groups. Independent recomputation matched all six aggregates. Raw rows, parameters and client timings are private. |
| Explain | For player 1, forced index and natural scans each returned six documents. The index examined six keys and six documents. The collection scan examined 54 documents. |
| Recovery | Database Tools 100.20.1 restored 162 documents with zero failures to a new local database. All five collections matched on documents, indexes and options. This backup predates live synchronization. |
| Migration rehearsal | A separate local MongoDB instance and SQLite-translated fixture passed the joint runner, including version pinning, retry, three comparisons and deliberate drift detection. Live comparisons are pending. |

See [MongoDB setup](database/mongodb/MONGODB_SETUP.md) for reproduction and evidence locations.

## Oracle finalization evidence

- Rechecked all 35 live seed tables against the PR #2 hashes. All 4,194 rows matched, with 6.375 MiB allocated of 10 MiB.
- Captured a live plan comparison for the same COUNT query. Excluding AX_CAPACITY gave a constraint index plus table access at estimated cost 3. With AX_CAPACITY, Oracle chose its covering range scan at estimated cost 1. A true before-DDL comparison is included in the disposable restore workflow.
- Recorded all 48 query concepts, row counts, sample binds and interpretations. The complete result rows and timings are in ignored private evidence. See [query verification](docs/oracle/query-verification.md).
- Exported a coherent private Oracle snapshot and verified exact equality of all 4,194 visible rows against an isolated SQLite fixture rebuild. The guarded Oracle restore requires a separate empty owner.
- The FreeSQL owner lacks CREATE ROLE, CREATE USER and GRANT ANY ROLE. Reader authorization verification requires a DBA-enabled disposable environment. The committed concurrent capacity test requires its own disposable seeded schema. Both harnesses and repeat commands are in [Oracle finalization](docs/oracle/ORACLE_FINALIZATION.md).
- Prepared the [backend API contract and endpoint plan](docs/integration/backend-api-contract.md) for review after integration parity.

## Live database integration on Ashar's PC

Verified both stores using the merged implementation at `bc2042b`. The five MongoDB collections, 13 indexes, 162 fixtures, CRUD, validators and Q49–Q60 passed. The joint run inserted 56 tournament and 229 registration snapshots, reused every document on retry and matched all three retrievals on both engines in each phase. Both read-only Oracle comparisons exactly matched the private 4,194-row baseline across all 35 tables. The databases are ready for application development. See the [live verification report](docs/integration/live-verification.md) for counts, commands and private evidence locations.

## Application phase 1 · backend

- Verified the FastAPI server locally against Oracle FreeSQL and local MongoDB. Swagger returned HTTP 200 and both database health probes passed.
- All 60 existing retrievals passed through the Admin Query Center. Four CRUD families passed, including draft visibility and protection of referenced records.
- Verified signup, login, logout, role and ownership checks, scoped registration, receipt retry, refund bounds, bracket seeding, check-ins, independent review, dispute and payout through HTTP tests. Verified dashboard, analytics and current snapshot status.
- A private MongoDB test database verified synchronization, drift detection, telemetry and evidence writes. The five working collections still contained 447 documents. The Oracle baseline matched all 4,194 visible rows across 35 tables after rollback-safe testing. The [backend report](docs/integration/backend-api-contract.md) and [frontend handoff](docs/integration/frontend-handoff.md) list the interfaces and scope limits.

## Application phase 2 · frontend

- Built the React/Vite site, default dark and persistent light themes, approved ArenaX branding, and role-aware workspace. Oracle and MongoDB data flow through the existing FastAPI API.
- Verified public discovery, live totals, format filtering, bracket navigation and zoom, published prizes, theme persistence and six responsive widths in Edge. Protected browser requests used real FastAPI and a rollback-only Oracle fixture connection.
- Verified browser sign-in and sign-out, role-aware navigation, game title/venue/team/tournament CRUD, all 60 Query Center executions, live finance, MongoDB charts and enabled integration status. Production build, TypeScript and lint passed.
- Verified the four-slot browser scenario from signup and tournament publication through solo registration and receipt confirmation. The public page showed one of four slots confirmed and finance showed PKR 1,000 gross.
- The [web runbook](frontend/README.md) includes startup and demo commands. The [route and architecture guide](docs/integration/application-web.md) maps the application to its API boundaries. Keep screenshots under ignored `evidence/frontend/`.

## Technical finalization

- Added owner-controlled round-robin generation and settlement using the existing Oracle schema. Confirmed rosters are frozen. The last verified match triggers settlement for a generated league. Existing payout procedures handle allocated prizes, and repeated requests reuse the recorded result.
- Live Oracle API and Edge browser tests verified the league workflow with rollback-only fixtures. Browser coverage included two team registrations, frozen rosters, match check-ins, independent result verification, a decided dispute, standings, payout, finance, MongoDB analytics and synchronization to a disposable local database. The separate solo browser workflow again confirmed one of four places and PKR 1,000 gross.
- Rechecked all 4,194 original Oracle records, six approved demo rows and 447 MongoDB documents. All 35 Oracle tables, 280 validated constraints, 67 indexes, eight triggers and six views were present, with no invalid objects. Local and Atlas each matched five validators and 13 indexes. All three cross-database comparisons matched. The 4,200-row private Oracle export matched its source.
- All 60 Query Center retrievals passed against the existing Oracle and MongoDB databases. Frontend lint, TypeScript and production build passed. The [technical handoff](docs/integration/technical-finalization.md) records individual tests, evidence and the commands for completing outstanding checks.
- Reran the Oracle rollback, single-elimination lifecycle, placement and winner-slot scripts. All passed. The covering `AX_CAPACITY` plan again had estimated cost 1 versus 3 with the index excluded by a hint. The latest storage allocation was 6.438 MiB of 10 MiB.

## Development wind-up

- Local `main` was synchronized with GitHub at `c2df99d`. The [cloud PR](https://github.com/asharr-1shera23z/ArenaX/pull/8) contains the currently deployed Render release. The [technical PR](https://github.com/asharr-1shera23z/ArenaX/pull/9) contains league scheduling and settlement.
- The Atlas migration used separate migration and restricted runtime identities. The cloud baseline includes 56 tournament and 229 registration snapshots. All three comparisons were verified again through the hosted Integration API with the existing pinned version.
- GitHub Actions is enabled and the Cloud image workflow is active. The Docker job is queued with no runner assigned. GitHub reported delayed runner assignments caused by a backlog of runner update events. The merges and Render branch switch await successful checks. See the [Docker job](https://github.com/asharr-1shera23z/ArenaX/actions/runs/52822898369/job/163512868984) and [runner incident](https://www.githubstatus.com/incidents/7tc25rmr251l).
- The [existing Render site](https://arenax-th7n.onrender.com) passed HTTPS, branded SPA deep links, closed signup, both database health checks, player and admin login, denied player finance and query access, representative Oracle and MongoDB queries and logout. The new league workflow awaits a merged, deployed revision. See private `evidence/windup-render-live.txt`.
- The detached combined candidate resolved the sole progress-tracker conflict while preserving both branches. The locked frontend install, lint, TypeScript, production build, runtime OpenAPI comparison and hosted security tests passed. Local hosted startup used the Render launcher, a dynamic loopback port, Oracle TCPS and Atlas. Branded SPA refresh, league standings and settlement authorization passed. The Docker image build remains the GitHub gate.
- Edge passed the combined league workflow through payout and isolated snapshot synchronization. The solo receipt test confirmed one of four places and PKR 1,000 gross. The Oracle export again matched all 4,200 rows across 35 tables, and local MongoDB and Atlas matched all 447 documents, five validators and 13 indexes. Private results use the `evidence/windup-*.txt` prefix.
- Every combined regression suite exited successfully. This includes all 60 queries, four CRUD families, league and bracket lifecycle, financial rollback and retry, role and ownership checks, admin operations, analytics, and isolated MongoDB synchronization and drift detection.
- Use [Explore ArenaX](docs/integration/website-navigation.md) for logins, roles, public pages and workspace workflows.

## Pending

- Ashar collects two-reader role evidence in a DBA-enabled environment and runs the Oracle restore and committed event 56 last-slot race on a disposable copy. Capture the true before/after index plans during that restore and retain the original pre-index evidence if available. Optional materialized views require privileges.
- Obtain Zarak's private MongoDB evidence, collect the original normalization source artifacts, retain instructor guidance and verify recovery on a second machine. Binary evidence transfer remains pending. See [compliance](docs/requirements/compliance.md) and [traceability](docs/requirements/traceability.md).
