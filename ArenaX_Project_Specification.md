# ArenaX — Esports Tournament & League Management System
**Project proposal and implementation specification | CSC270 Database Systems | Version 2.0 | FreeSQL + two-person delivery**

Every match, every rupee, one verified record.

## Quick start: what both members do first
**Recommended setup:** two separate FreeSQL accounts and schemas for development, one private GitHub repository, one shared schema contract, and one designated integration computer. Ashar is proposed as Member A; Member B is the second teammate (name not supplied). Both can develop independently without overwriting each other's database. One final backend connects to one integrated Oracle schema and one MongoDB database; no cross-schema joins are required.

| Order | Action | Owner |
|---|---|---|
| 1 | Sign in to FreeSQL, test personal schema and Python connectivity | Both, independently |
| 2 | Agree on scope, IDs, ERD/EERD, table contracts and API responses | Both |
| 3 | Create private repository, branches and common schema scripts | A leads; B reviews |
| 4 | Build Oracle foundation and competition services | A |
| 5 | Build MongoDB, analytics and GUI using agreed contracts | B |
| 6 | Merge code and install full schema/seed in integration environment | A leads; B verifies |
| 7 | Run live end-to-end workflow and capture report evidence | Both |

The detailed work split, connection procedure and integration checklist appear in sections 19–21. Do not start separate incompatible applications.

## 1. Executive proposal
ArenaX is a database-driven web application for a medium-sized esports organiser conducting online and LAN events. It replaces disconnected registration spreadsheets, bracket tools, payment records and chat-based disputes with a traceable workflow. The system manages players, teams, tournament entries, match results, referee verification, disputes, sponsorships, tickets and recorded prize payouts. Its distinguishing feature is enforceable competition integrity combined with real Oracle and MongoDB retrievals through the GUI.

Objectives: enforce eligibility and roster locks; prevent oversold slots and duplicate payouts; maintain verifiable results; provide role-specific access; produce live financial and performance reports; demonstrate relational and document databases, normalization, queries and transaction management. Success means a complete tournament can be run through the GUI without manually editing database rows.

Academic basis: ArenaX Concept, pp. 1–4; CSC270 DB Syllabus, pp. 1–2; DB CDF, pp. 1–2; DB Lab Manual, pp. 2–4; Theory Assignments 1–4. The lab manual uses Oracle and MongoDB; the CDF targets relational/non-relational processing and a medium-size enterprise system. Exact instructor-specific project rubric and required query count are not established. All counts and stack choices below are proposed targets, not confirmed requirements. Existing-system study: investigate Toornament public documentation and document actual findings before claiming a comparison; the concept names it as a reference, not completed research.

## 2. Scope and release priorities
MVP: authentication, player/team management, solo or team tournament entries, online/LAN tournament setup, single-elimination brackets, fee recording, roster lock, match scores, referee verification, dispute deadline, payout records, SQL/MongoDB reports and query center. Support zero-fee tournaments. Implement a tournament's competitor type as fixed SOLO or TEAM. Use single elimination with power-of-two bracket sizes and explicit byes; require at least two confirmed entries. Release 2: round-robin league stages, sponsorships, LAN tickets, advanced analytics, CSV exports and optional materialized views refresh controls. Include sponsorships and tickets in final target if time permits; do not delay core integrity for them. Exclude real payment processing, game execution, streaming, automatic anti-cheat, live game APIs and double-elimination unless explicitly approved. All sample statistics are manually entered or seeded, clearly identified as demonstration data.

## 3. Users and permissions
| Role | Main permissions | Restrictions |
|---|---|---|
| Administrator | Manage roles, accounts, bans, audit history, query center | No silent changes to finalized results |
| Organiser | Own tournaments, fee confirmations, stages, referee assignment, finance | Cannot verify own match unless separately authorized and conflict-free |
| Captain | Own team, roster, entry, check-in, dispute | Cannot alter locked roster or official result |
| Player | Own profile, solo entry, schedule, personal stats | Cannot change other players' records |
| Referee | Assigned matches, score submission/verification, assigned disputes | No conflict of interest, no unassigned matches |
| Sponsor | Own sponsorships and approved aggregate reports | No private player or payment details |
| Public visitor | Published tournaments, finalized brackets and standings | Read-only, no private information |

Use overlapping user roles; a captain is a team membership role, not necessarily an exclusive user subtype. Sponsor organization accounts may be associated with individual users. All access enforced server-side and scoped to ownership; hidden buttons alone are insufficient.

## 4. End-to-end workflow
1. Organiser creates DRAFT tournament, selects title, competitor type, format, capacity, roster size, fee, deadline, dates, online/LAN details and prize allocations. Publish to OPEN only after validation.
2. Player registers account; captain creates team and invites players. Accepted members appear in roster history. Solo player may enter SOLO events directly.
3. Applicant selects tournament; backend checks deadline, bans, age policy, required roster size, duplicate entry and duplicate player in same tournament. Create PENDING entry; pending entries do not reserve slots.
4. Organiser records fee confirmation (or zero-fee confirmation). In one Oracle transaction lock tournament row, recheck eligibility and capacity, insert confirmed roster snapshot and payment if applicable, mark entry CONFIRMED, commit. Roll back all on error. Use unique payment reference and idempotency key. For external payments, ArenaX records confirmations only; rollback does not reverse an external transfer.
5. At deadline organiser locks entries. Freeze tournament roster snapshots; seed confirmed entries and create bracket matches plus predecessor links. Handle byes without fictitious scores. No new registrations after lock.
6. Match participants check in. Assigned referee records game scores or forfeit with reason. Validate best-of series and determine provisional winner.
7. Referee verifies submitted result, creating VERIFIED_PENDING_WINDOW status with a 30-minute dispute deadline. No downstream advancement yet. Captain/solo competitor can file within that window; filing sets DISPUTED and records evidence references.
8. Independent referee reviews dispute; uphold, correct or order replay. Preserve old result revisions. A corrected/replayed result starts a new verification window; an upheld decision can finalize only once original window closes and no open dispute remains.
9. Finalization locks match, checks deadline and unresolved disputes, marks official winner, fills next match slot and updates audit in one Oracle transaction. For league mode calculate standings from finalized results. Repeated finalization is idempotent.
10. Final match completes; tournament moves to COMPLETED only when all required matches are finalized. Organiser creates payout records from configured prize allocations; reject if unresolved disputes, incorrect placement or duplicate payout. Mark SETTLED when all required payouts recorded. Generate financial and performance reports.

### State transitions
Tournament: DRAFT -> OPEN -> LOCKED -> IN_PROGRESS -> COMPLETED -> SETTLED. CANCELLED allowed before settlement only through explicit cancellation/refund procedure; MVP may restrict cancellation to pre-start. Entry: PENDING -> CONFIRMED -> WITHDRAWN or DISQUALIFIED; historical payments remain. Match: SCHEDULED -> CHECKED_IN -> RESULT_SUBMITTED -> VERIFIED_PENDING_WINDOW -> FINALIZED; DISPUTED -> VERIFIED_PENDING_WINDOW or SCHEDULED (replay). Dispute: OPEN -> UNDER_REVIEW -> RESOLVED. Payout: PENDING -> RECORDED or CANCELLED. Use UTC timestamps, display local time in Asia/Karachi. Finalize via explicit organiser/referee action or scheduled worker; always recheck conditions in DB.

## 5. Functional requirements and modules
| Module | Required functionality | Output |
|---|---|---|
| Accounts | Register, login, roles, password hashing, bans | Authorized dashboard |
| Teams | Create, invite/accept, membership history, roster lock | Team profile and snapshots |
| Tournaments | Create, publish, edit before lock, search, seed, stages | Tournament detail and bracket |
| Registration | Eligibility, payment confirmation, withdrawal | Entry receipt and slot counts |
| Competition | Schedule, check-in, series scores, verify, finalize | Bracket, standings, history |
| Disputes | File, evidence, assign independent referee, resolve | Case history and status |
| Finance | Fees, refunds, sponsorships, tickets, payouts | Ledger and reconciliation |
| Analytics | SQL reports, MongoDB stats, filters, charts | Live tables and exports |
| Query center | Catalog, parameters, run, query text, rows/time | Instructor demonstration |

Non-functional: responsive desktop-first UI; keyboard-accessible forms; clear loading/error/empty states; persistent records after restart; no plaintext passwords or credentials in repo; parameterized queries; least privilege; transaction rollback; indexes for common access paths; reproducible setup and synthetic seed data. Target common local retrievals under two seconds on demo dataset, measure rather than promise. Record audit events for sensitive changes, without passwords or private evidence content.

## 6. Business rules and integrity
BR01 unique email and gamer tag (case-normalized). BR02 no overlapping active membership in same team; allow historical rejoin. BR03 one captain per active team. BR04 only accepted, eligible players in snapshot. BR05 one entry per competitor/tournament; one player per tournament roster snapshot. BR06 entry type matches event type. BR07 confirmed entries never exceed capacity. BR08 fee amount/currency validated against registration snapshot; confirmed reference unique. BR09 no edits to locked roster snapshots except controlled disqualification. BR10 each stage belongs to one tournament; all match participants belong to that event. BR11 no self-match or cyclic bracket links. BR12 game number unique within match; scores nonnegative; series winner derived from valid games. BR13 referee must be assigned and independent of involved teams. BR14 disputes only by affected competitor before deadline. BR15 no advancement until verified, deadline elapsed, no open dispute. BR16 result revisions immutable; finalized result correction outside MVP requires explicit downstream reconciliation. BR17 payout only for official placement, no unresolved dispute, no duplicate allocation. BR18 all money amounts nonnegative, PKR currency for MVP; distinguish inflows/refunds/outflows. BR19 LAN requires venue; online requires platform. BR20 ticket sales cannot exceed venue/event ticket capacity. BR21 sponsor sees only own records and public/approved aggregate metrics. BR22 MongoDB documents must reference existing Oracle IDs via backend checks. BR23 deletion restricted for historical records; cancel or deactivate instead. BR24 all sensitive mutations logged with actor and timestamp.

## 7. Conceptual ERD/EERD design
Strong entities: User, Player, Team, Tournament, GameTitle, Venue, Stage, Match, Sponsor, Dispute, Payment. Weak entity: Game, identified by (match_id, game_no), total participation in Match. M:N Player–Team resolved through RosterMembership with join/leave dates; Competitor–Tournament via Registration; Match–Referee via RefereeAssignment. 1:N Tournament–Stage, Stage–Match, Match–Game, Match–Dispute. Recursive bracket relation Match -> Match via BracketLink (winner source, target slot). Specialization Tournament -> OnlineTournament or LANTournament (total, disjoint); User -> Player, Organiser, Referee profiles (partial, overlapping). Category Competitor derives from union of Player and Team, exactly one per competitor. Sponsorship targets a particular Registration (aggregation of competitor entry in tournament). Composition: Match owns Games, which cannot exist independently. Ternary relationship IncidentReport links referee, match and player with incident number, type, timestamp and notes; validate player participated. Multivalued player languages and supported game titles modeled separately only if useful to the requirements. Draw Chen-style ERD/EERD with min/max cardinalities, participation, partial keys, subtype constraints and relational mapping; additionally provide crow's-foot implementation diagram. No claim that diagrams are already implemented.

## 8. Proposed relational schema (logical starting point)
PK is first ID unless stated; FK references named parent. Use Oracle NUMBER identity IDs, VARCHAR2, TIMESTAMP WITH TIME ZONE, NUMBER(12,2) for money, CHECK/UNIQUE/FK/NOT NULL. Avoid reserved identifiers. Finalize data dictionary before SQL implementation.
| Relation | Key attributes and relationships |
|---|---|
| USERS | user_id, email UQ, password_hash, display_name, status, created_at |
| ROLES / USER_ROLES | role_id, role_name UQ; composite PK(user_id, role_id) |
| PLAYERS | player_id PK/FK USERS, gamer_tag UQ, birth_date |
| ORGANISERS / REFEREES | user_id PK/FK USERS, organization_name or certification |
| TEAMS | team_id, name UQ, created_by FK USERS, status |
| ROSTER_MEMBERSHIPS | membership_id, team_id FK, player_id FK, role, joined_at, left_at |
| PLAYER_BANS | ban_id, player_id FK, start_at, end_at, reason |
| GAME_TITLES | title_id, name UQ, publisher |
| VENUES | venue_id, name, city, capacity |
| TOURNAMENTS | tournament_id, organiser_id FK, title_id FK, name, format, entry_type, modality, capacity, roster_size, entry_fee, deadline, start_at, status |
| ONLINE_TOURNAMENTS / LAN_TOURNAMENTS | tournament_id PK/FK, platform or venue_id FK, ticket_capacity |
| COMPETITORS | competitor_id, player_id nullable FK UQ, team_id nullable FK UQ; exactly one nonnull |
| REGISTRATIONS | registration_id, tournament_id FK, competitor_id FK, fee_snapshot, status, registered_at; UQ(tournament_id, competitor_id) |
| REGISTERED_ROSTER | registration_id FK, tournament_id FK, player_id FK; PK(registration_id, player_id), UQ(tournament_id, player_id); enforce paired tournament/registration FK |
| PAYMENTS | payment_id, registration_id FK, amount, method, reference UQ, status, recorded_at |
| STAGES | stage_id, tournament_id FK, name, stage_order, format |
| MATCHES | match_id, stage_id FK, round_no, scheduled_at, best_of, status, verified_at, dispute_deadline, final_result_id nullable |
| MATCH_PARTICIPANTS | match_id FK, slot_no, registration_id FK nullable, checked_in_at; PK(match_id, slot_no) |
| BRACKET_LINKS | source_match_id FK, target_match_id FK, target_slot; PK(source_match_id), UQ(target_match_id,target_slot) |
| MATCH_GAMES | match_id FK, game_no, score_a, score_b, status; PK(match_id,game_no) |
| MATCH_RESULTS | result_id, match_id FK, revision_no, winner_registration_id FK, submitted_by FK, verified_by FK, reason, created_at; UQ(match_id,revision_no) |
| REFEREE_ASSIGNMENTS | match_id FK, referee_id FK, assigned_at; PK(match_id,referee_id) |
| DISPUTES | dispute_id, match_id FK, result_id FK, raised_by FK, reason, status, created_at |
| DISPUTE_DECISIONS | decision_id, dispute_id FK, referee_id FK, outcome, notes, decided_at |
| INCIDENT_REPORTS | incident_id, referee_id FK, match_id FK, player_id FK, type, recorded_at |
| SPONSORS / SPONSOR_USERS | sponsor_id, name; composite PK(sponsor_id,user_id) |
| SPONSORSHIPS | sponsorship_id, sponsor_id FK, registration_id FK, amount, date, status |
| REFUNDS | refund_id, payment_id FK, amount, reason, reference UQ, status |
| TICKETS | ticket_id, tournament_id FK, buyer_id FK, price, status, reference UQ |
| PRIZE_ALLOCATIONS | tournament_id FK, placement, amount; PK(tournament_id,placement) |
| PRIZE_PAYOUTS | payout_id, tournament_id, placement, registration_id FK, amount, reference UQ, status; UQ(tournament_id,placement), FK to allocation |
| AUDIT_EVENTS | event_id, actor_id FK, entity_type, entity_id, action, timestamp, correlation_id |

This is a provisional design of roughly 35 physical relations including role/profile splits. Remove optional tables only by documenting scope changes. Ensure all cross-event links are constrained by composite FKs or transaction procedures, and final_result_id references a result of that same match. The roster's redundant tournament_id supports enforceable uniqueness; document dependency and choose a normalized alternative or deliberate controlled redundancy. For immutable game evidence after correction, version game rows with result revisions or add game revision history; do not overwrite historical scores.

## 9. Normalization and database objects
Show unnormalized tournament registration spreadsheet with repeated players and payment fields. Convert to 1NF (one player per row), 2NF (separate player, tournament and registration facts), 3NF (separate game title, organiser, venue and payment facts), then check BCNF per relation using candidate keys and minimal FD sets. Example FDs: player_id -> gamer_tag, birth_date; tournament_id -> organiser_id, title_id, fee; (tournament_id, competitor_id) -> registration_id, status; (match_id, game_no) -> scores. Explain anomalies, closure, lossless join and dependency preservation. If independent player languages and supported titles are modeled, show 4NF decomposition. Do not claim BCNF without verifying all FDs. Document deliberate denormalization such as snapshot values and materialized summaries.

DDL scripts create tables, constraints and sequences/identity; DML scripts seed and demonstrate inserts/updates/deletes on safe draft records; DCL grants/revokes on scoped views and procedures; TCL commit/rollback/savepoints. Views: V_PUBLIC_RESULTS, V_CONFIRMED_ENTRIES, V_TOURNAMENT_REVENUE, V_REFEREE_WORKLOAD, V_TEAM_HISTORY, V_PENDING_PAYOUTS. Optional materialized view MV_HISTORICAL_EVENT_SUMMARY with explicit refresh timestamp. Indexes on tournament status/deadline, registrations(tournament_id,status), matches(stage_id,status), disputes(match_id,status), payment references and MongoDB match/player fields. Demonstrate EXPLAIN PLAN before/after index on suitable dataset. Procedures for confirm_registration, lock_and_seed, verify_result, finalize_match, record_payout; use row locking and explicit transaction boundaries; no commits hidden in unrelated triggers. Triggers may record audit or protect immutable fields where appropriate.

## 10. MongoDB design and synchronization
Oracle is authoritative for users, entries, official results and money. MongoDB owns flexible telemetry and evidence metadata; do not duplicate official winner as a competing source of truth. Collections: match_telemetry (match_id, game_no, result_revision, title, map, players array with player_id and title-specific stats, source, recorded_at); dispute_evidence (dispute_id, uploader_id, evidence_type, private file reference, checksum, notes, timestamp); player_activity (player_id, event_type, timestamp, metadata). Use unique compound index on telemetry match_id/game_no/revision and indexes on players.player_id and evidence dispute_id. Validate JSON schema and allowed nonnegative stats; store evidence files privately, metadata in MongoDB. SQL ID references are application-enforced, not foreign keys in MongoDB.

Example telemetry: {"match_id":101,"game_no":1,"result_revision":1,"title":"Valorant","map":"Ascent","players":[{"player_id":12,"kills":24,"deaths":12,"assists":6,"agent":"Jett"}],"source":"manual"}. For Tekken use rounds_won and character rather than kills. Separate game-specific leaderboards; do not compare incompatible metrics. Use find/projection/sort, insertOne, updateOne, deleteOne (draft only), aggregate with $match, $unwind, $group, $sort, $project, $lookup only between MongoDB collections when justified.

Cross-store consistency: do not promise a shared atomic Oracle/MongoDB transaction. Keep core tournament decisions in Oracle. Use an Oracle outbox or a retryable pending evidence/telemetry operation with unique correlation ID, idempotent Mongo upsert, status and retry; UI shows pending/failed sync, never silently invents data. Evidence availability must be verified before decision when required. Include orphan/reconciliation check. Back up both stores separately and test restore. Replication/sharding demonstration optional if instructor requests; do not falsely claim configured cluster.

## 11. GUI design and screen specification
One responsive web application, dark navy (#10101E), violet (#8257EC), cyan (#24CEDA), readable neutral text, consistent status chips. Public landing page shows published events; login routes to role-specific dashboard. Sidebar: Overview, Tournaments, Teams, Matches, Disputes, Finance, Analytics, Query Center (admin only). Use searchable tables, pagination, filters, accessible form labels, confirmation dialogs, and real status messages. No hardcoded operational totals, fabricated charts, or fake success responses.

| Screen | Actions and data retrievals |
|---|---|
| Public home / tournament list | Search by title, format, city, date; view capacity, fee, deadline and finalized standings |
| Login / profile | Authenticate, role switch if authorized, edit own profile |
| Organiser dashboard | Live counts of active events, confirmed entries, receipts, open disputes; upcoming matches |
| Tournament editor | Create draft, prize split, rules, publish, lock and seed |
| Team / roster manager | Invite, accept, remove before lock, membership history, roster eligibility |
| Registration / fee desk | Apply, list pending entries, confirm fee, withdraw, view receipt and slot availability |
| Match bracket | Render actual bracket links, participants, match statuses and results; drill down |
| Referee workspace | Assigned matches, check-in, score form, verify, finalize when eligible |
| Dispute center | Submit case, evidence upload, independent assignment, timeline, decision |
| Finance desk | Fee/refund ledger, sponsorship, ticket receipts, prize eligibility and payout recording |
| Analytics | Filter by event/title/date/team, SQL revenue charts, MongoDB statistics, drill-down and export |
| Sponsor portal | Own sponsorships, sponsored entry results and permitted summaries |
| Admin / query center | Account roles, bans, audit log, catalog of safe executable queries, result grids |

Query center: select query ID and parameters, display purpose, database engine, relevant SQL or Mongo pipeline, run via predefined API, show actual rows, columns, row count, elapsed database/request time clearly labeled, error/empty states, pagination and CSV export. No arbitrary SQL input. Query texts must match real execution, with bind placeholders rather than secrets. Only authorized read-only queries accessible; do not expose private data. Every applicable screen uses same service/query logic as the query center, not duplicate mock data.

## 12. Retrieval catalog — 60 proposed live queries
Each Q ID maps to a SQL or Mongo file, API handler, GUI report and test fixture. Parameters such as tournament_id, game_title, date range and player_id must be bound and validated. For all/every queries define the required set and exclude empty sets where appropriate. Counts below are a planning target, not an instructor mandate.

| ID | Retrieval | Concept / screen |
|---|---|---|
| Q01 | Published open tournaments | SELECT WHERE / discover |
| Q02 | Events by game and modality | AND / discover |
| Q03 | Search team names | LIKE / teams |
| Q04 | Upcoming matches by date range | BETWEEN / schedule |
| Q05 | Confirmed entries sorted by date | ORDER BY / registration |
| Q06 | Pending fee records | WHERE / finance |
| Q07 | Players without optional profile data | IS NULL / admin |
| Q08 | Distinct supported tournament formats | DISTINCT / filter |
| Q09 | Uppercase gamer tags and name lengths | UPPER LENGTH / players |
| Q10 | Days until entry deadline | Date functions / discover |
| Q11 | Format registration timestamps | TO_CHAR / receipts |
| Q12 | Display missing optional fields | NVL / reports |
| Q13 | Team roster with player names | INNER JOIN / teams |
| Q14 | Tournament entries with competitor names | multi-join / registration |
| Q15 | Teams including those with no registrations | LEFT JOIN / teams |
| Q16 | Referees including those without assignments | LEFT JOIN / referee |
| Q17 | Match participants and game scores | multi-join / matches |
| Q18 | Previous and next bracket match | self-join / bracket |
| Q19 | Teams with prior head-to-head match | self-join / history |
| Q20 | Payments and associated refunds | LEFT JOIN / ledger |
| Q21 | Disputes with referee decision history | multi-join / disputes |
| Q22 | Sponsor entries and event placements | multi-join / sponsor |
| Q23 | Events above average confirmed participation | subquery / analytics |
| Q24 | Teams with no finalized losses in selected event | NOT EXISTS / analytics |
| Q25 | Players with no registrations | NOT EXISTS / admin |
| Q26 | Events whose fee exceeds average fee | scalar subquery / analytics |
| Q27 | Competitors with all required league fixtures finalized | double NOT EXISTS / league |
| Q28 | Players in every selected required event | division equivalent / analytics |
| Q29 | Completed tournaments with outstanding payout | EXISTS / finance |
| Q30 | Matches awaiting finalization with no open disputes | correlated subquery / referee |
| Q31 | Confirmed entry count by tournament | COUNT GROUP BY / dashboard |
| Q32 | Gross confirmed fee receipts by event | SUM / finance |
| Q33 | Events with more than N entries | HAVING / analytics |
| Q34 | Average fee by game title | AVG / analytics |
| Q35 | Maximum and minimum event prize allocation | MAX MIN / finance |
| Q36 | Finalized wins per competitor | GROUP BY / leaderboard |
| Q37 | Referee completed match and dispute workload | aggregation / referee |
| Q38 | Monthly net receipts after refunds | grouping / finance |
| Q39 | Competitors entered in either of two events | UNION / analytics |
| Q40 | Competitors entered in both selected events | INTERSECT / analytics |
| Q41 | Registered competitors minus confirmed competitors | MINUS / registration |
| Q42 | Combine fee and ticket ledger rows | UNION ALL / finance |
| Q43 | Public finalized match results | V_PUBLIC_RESULTS / public |
| Q44 | Confirmed entries and roster summary | V_CONFIRMED_ENTRIES / organiser |
| Q45 | Event revenue breakdown | V_TOURNAMENT_REVENUE / finance |
| Q46 | Referee workload report | V_REFEREE_WORKLOAD / admin |
| Q47 | Team participation history | V_TEAM_HISTORY / teams |
| Q48 | Pending eligible payouts | V_PENDING_PAYOUTS / finance |
| Q49 | Telemetry by match and game | Mongo find / match detail |
| Q50 | Stats of selected player | Mongo array filter/projection / player |
| Q51 | Games by title and map | Mongo find / analytics |
| Q52 | Evidence for assigned dispute | Mongo find / disputes |
| Q53 | Player activity by date range | Mongo range/sort / admin |
| Q54 | Recent telemetry records by source | Mongo sort/limit / admin |
| Q55 | Total kills per Valorant player | unwind/group/sort / stats |
| Q56 | Kill/death ratio (zero deaths handled) | aggregation/project / stats |
| Q57 | Average assists per player per game | aggregation / stats |
| Q58 | Most played maps by title | group/count / analytics |
| Q59 | Tekken rounds won by player/character | match/unwind/group / stats |
| Q60 | Evidence counts by type and dispute | group / dispute analytics |

For report include representative RA selection/projection, joins, union/intersection/difference, rename, division and grouping expressions; corresponding TRC/DRC for safe range-restricted queries. Implement equivalent SQL in GUI, not necessarily separate algebra/calculus runtime. All 60 retrievals must either be implemented by final target or explicitly recorded as deferred, with no fake outputs. Q27 requires league extension; Q42 requires tickets; Q22 requires sponsorships.

## 13. Technology and API architecture
React + TypeScript + Tailwind CSS + Recharts frontend; Python FastAPI + Pydantic backend; python-oracledb and PyMongo drivers; Oracle Database and MongoDB. Use pinned compatible dependencies and document actual versions after environment verification. Browser -> REST API -> service/authorization layer -> repositories -> DBs -> JSON response -> GUI. No direct browser-to-database connections. Run frontend and backend on localhost; use Oracle FreeSQL as the remote relational database and MongoDB locally on each developer computer (or separate Atlas databases if desired). The final integration backend uses a single selected FreeSQL schema and one MongoDB database. Local Oracle Database Free is a fallback only if FreeSQL connectivity or privileges block required functionality. See section 19. Never silently replace Oracle with SQLite or MongoDB with in-memory JSON.

| API route (illustrative) | Purpose |
|---|---|
| POST /api/auth/register, /login | Register and authenticate |
| GET /api/me | Current user and allowed roles |
| GET/POST /api/tournaments | Browse/create events |
| PATCH /api/tournaments/{id} | Edit allowed fields |
| POST /api/tournaments/{id}/publish, /lock | Validate state and seed |
| GET/POST /api/teams | Team directory/create |
| POST /api/teams/{id}/invitations | Invite players |
| POST /api/invitations/{id}/accept | Accept membership |
| POST /api/tournaments/{id}/registrations | Apply |
| POST /api/registrations/{id}/confirm | Atomic fee/slot confirmation |
| GET /api/tournaments/{id}/bracket | Retrieve actual bracket |
| POST /api/matches/{id}/check-in, /results | Check-in and submit result |
| POST /api/matches/{id}/verify, /finalize | Verify and finalize |
| POST /api/matches/{id}/disputes | Open dispute |
| POST /api/disputes/{id}/decision | Resolve with audit trail |
| POST /api/tournaments/{id}/payouts | Record eligible payout |
| GET /api/reports/{report_id} | Live business report |
| GET /api/queries | Authorized query catalog |
| POST /api/queries/{query_id}/run | Safe parameterized retrieval |
| GET /api/health | Actual Oracle and Mongo connectivity |

Use HTTP 401/403 for authentication/authorization, 404 missing entity, 409 invalid transition/conflict, 422 validation failure, 503 unavailable DB. Structured errors with code/message, no internal credentials or stack traces. Use stable pagination and consistent response schemas. Password hashing via maintained Argon2/bcrypt library, secure session or token strategy, CSRF protection where cookies used, rate limit login, restrict file upload size/type, private evidence access. Backend must perform object-level permission checks.

## 14. Repository and deliverables
```text
ArenaX/
  README.md
  AGENTS.md
  .env.example
  docs/
    proposal.md  requirements.md  business_rules.md
    erd.drawio  eerd.drawio  relational_schema.md
    normalization.md  data_dictionary.md  query_catalog.md
    relational_algebra_calculus.md  test_report.md
  database/oracle/
    01_schema.sql  02_constraints.sql  03_seed.sql
    04_views.sql  05_indexes.sql  06_procedures.sql
    07_grants.sql  queries/  tests/
  database/mongodb/
    collections.js  indexes.js  seed.js  queries/  tests/
  backend/
    app/  tests/  requirements.txt
  frontend/
    src/  tests/  package.json
  scripts/
    setup  seed  verify  backup  restore
  evidence/
    screenshots/  query_outputs/  test_results/
```
Keep actual filenames platform-appropriate; README includes Windows setup, Oracle connection/service name, Mongo URI, migrations, demo accounts, run commands, tests, reset and backup/restore. No real credentials or personal data committed. Final report includes studied system, problem, stakeholder requirements, diagrams, mapping, FDs and normalization, SQL/MongoDB operations, outputs, GUI screenshots, testing, limitations, contributions and references. Presentation and one-page summary are proposed supplementary deliverables subject to rubric.

## 15. Development order and completion gates
| Phase | Build first / deliverable | Completion gate |
|---|---|---|
| 1 Requirements | Review concept, scope, rules, roles, use cases | Written assumptions and traceability matrix |
| 2 Design | ERD, EERD, schema, keys, data dictionary, normalization | Review relationships and constraints before migration |
| 3 Oracle | Real schema, seeds, constraints, procedures and transactions | Scripts run on each personal FreeSQL schema; core integrity tests pass |
| 4 MongoDB | Collections, validators, indexes, seeds, aggregation | CRUD and pipeline tests on actual MongoDB |
| 5 Queries | Catalog SQL and Mongo, parameters, expected results | Each query tested against deterministic dataset |
| 6 Backend | Auth, services, API routes, outbox/retry | Integration tests against both stores |
| 7 Frontend | Role dashboards, core workflows, query center | Every displayed operational value is API-derived |
| 8 Extensions | League, sponsor, tickets, enhanced reports | Features tested or marked deferred |
| 9 Finish | E2E tests, backups, report and viva | Clean setup and live demo from fresh environment |

Build a vertical slice after database foundation: create tournament -> register -> confirm -> retrieve confirmed entries in GUI. Then extend module by module. Do not wait for all decorative screens before testing database integration.

## 16. Testing and demonstration acceptance criteria
Seed deterministic fictional data: at least 3 game titles, 6 tournaments across states, 12 teams, 60 players, 4 referees, 2 organisers, 3 sponsors, 50 registrations across events, 30 match records, fee/refund records and varied Mongo documents. Include at least one fully consistent eight-entry tournament and fixtures producing nonempty results for each implemented query, plus empty cases. Counts are targets; generate valid related records rather than random contradictory rows.

| Test | Expected result |
|---|---|
| Create event, reload browser | Event persists and appears in SQL |
| Register valid team | Correct roster and pending entry |
| Invalid roster / banned player | Rejected without partial records |
| Duplicate player in same event | Rejected by constraint/procedure |
| Two simultaneous last-slot confirmations | Exactly one commits |
| Force failure after payment insert | Full Oracle transaction rollback |
| Edit locked roster | Forbidden; snapshot unchanged |
| Seed eight entries | Seven scheduled matches with valid links |
| Submit invalid series score | Rejected |
| Verify and try immediate advancement | Blocked until deadline |
| Open timely dispute | Match and payout held |
| Conflicted referee review | Rejected |
| Resolve dispute and finalize | Correct winner advances exactly once |
| Duplicate payout request | No second payment record |
| Unauthorized report or mutation | 403; no leakage |
| Add valid telemetry, run Q55 | Actual aggregate changes as expected |
| Mongo unavailable | Explicit unavailable/pending state, no fake stats |
| SQL unavailable | Explicit error, no fabricated results |
| Query filters / empty result | Correct bound parameters and empty display |
| Restart services and restore backup | Data persists; restoration verified |

For live viva, use a seeded event to show registration, last-slot rejection, rollback, bracket, disputed match, successful finalization and payout. Demonstrate Oracle query output and GUI output matching, then MongoDB document insertion and live stats changing. Use seeded elapsed deadlines or a test-controlled clock only in test environment; never bypass business rules in production. Save actual screenshots and test logs, not fabricated evidence.

## 17. Instructions for Codex (implementation contract)
Read this entire specification and the original concept before changing code. Inspect repository and existing environment; preserve unrelated user files. Treat proposed business rules as defaults and document deviations. Start with Phase 1–2, create a requirements-to-feature traceability matrix, ERD/EERD source diagrams, schema/data dictionary, normalization reasoning and migration plan. Then implement Phase 3 onward in small testable increments. Use explicit SQL for academic queries; do not hide all database operations behind ORM abstractions. Maintain a task checklist and update README after each milestone.

Non-negotiable: Oracle and MongoDB must be genuine data sources; GUI must not use hardcoded operational data. Never label a feature complete unless it is implemented and verified. If a database is unavailable, implement configuration and tests, report the blocker and exact commands for user verification, and do not claim integration tests passed. Do not invent credentials, external research, screenshots, query outputs or instructor requirements. Run tests after every phase, capture actual output, and list remaining failures. Use parameterized queries, explicit transactions, role checks and immutable audit history. Avoid destructive migrations against existing databases; use dedicated development schema and documented reset confirmation. Ask before changing agreed core scope or database engine. Keep optional features behind explicit milestones, and prioritize a reliable end-to-end tournament over unnecessary UI polish.

First task: create project folders and documentation, produce a coherent conceptual/logical model, identify all unresolved constraints, and validate the model against BR01–BR24. Provide a short summary of created files, design decisions, blockers and next implementation step. Do not immediately build a frontend mockup as the primary deliverable.

## 18. Open decisions before final submission
Confirm teacher approval of project topic, team size, exact mandatory query count, required diagram notation, Oracle version, MongoDB deployment expectations, final report template, hosting requirement and whether league/sponsorship/tickets are mandatory. Confirm available computer resources and FreeSQL schema privileges, quota and remote connectivity. The current proposal is a design specification, not an implemented application or verified final rubric compliance.


## 19. Oracle FreeSQL setup and constraints
Oracle FreeSQL (https://freesql.com/) is the proposed hosted Oracle database for this student prototype. Oracle confirms that registered users receive a personal schema and can connect external application code via SQL*Net. It is not necessary to install Oracle Server locally for the initial approach. The screenshot supplied by the user shows an anonymous HR sample worksheet; sign in before creating ArenaX objects.

### 19.1 Each member: first connection
1. Open FreeSQL, click Sign In and use your own Oracle account. Choose the same database version on both computers (26ai is shown in the supplied screenshot).
2. Select the personal schema in Navigator, not HR. Use the worksheet to run the following smoke test. Execute statements individually if needed.

```sql
SELECT USER FROM dual;
CREATE TABLE arenax_probe (id NUMBER PRIMARY KEY, label VARCHAR2(30));
INSERT INTO arenax_probe VALUES (1, 'ArenaX connected');
COMMIT;
SELECT * FROM arenax_probe;
```

3. Open Connect to the Database / Connect in the signed-in worksheet, select Python and generate a schema password if prompted. Copy the provided connection details, not the Oracle account password. Keep username, password and DSN private. Use the exact TCPS descriptor supplied for your schema; do not guess a service name or host.
4. Install Python dependencies in a virtual environment: `pip install oracledb python-dotenv`. Create local `.env` from `.env.example` with ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN, MONGO_URI and MONGO_DB. Never commit `.env` or credentials.
5. Run the Python test below. The row inserted through the browser must be visible to Python. Then insert a second row from Python, commit and verify in the worksheet. Drop only the disposable probe table after testing.

```python
import os
import oracledb
from dotenv import load_dotenv
load_dotenv()
with oracledb.connect(user=os.environ['ORACLE_USER'],
                      password=os.environ['ORACLE_PASSWORD'],
                      dsn=os.environ['ORACLE_DSN']) as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT id, label FROM arenax_probe')
        print(cur.fetchall())
        cur.execute('INSERT INTO arenax_probe VALUES (:1, :2)',
                    [2, 'Python connected'])
    conn.commit()
```

Run the insert portion only once or use a new ID. Use the official Python snippet from FreeSQL if it specifies additional connection options. Test both computers separately. Backend credentials remain server-side.

### 19.2 What to verify before committing to FreeSQL
| Capability | Action / fallback |
|---|---|
| Tables, keys, DML, joins, SQL reports | Run real schema and query scripts in personal schema |
| Views, indexes, triggers, PL/SQL | Create disposable objects and test privileges; document failures |
| Materialized views, GRANT/REVOKE, roles | Verify actual privileges; if unavailable demonstrate on local Oracle Free, subject to instructor approval |
| Concurrent transactions | Use two independent Python connections to the same test schema; test row locks and rollback |
| Quota and session limits | Check USER_TS_QUOTAS and USER_SYS_PRIVS if accessible; keep seed data compact |
| Recovery | Export versioned SQL scripts, seed and logical data; test restoration in disposable schema; do not claim server-level backup access |
| Internet / TCPS connectivity | Test on both networks; if blocked, resolve network or use local Oracle Free for demo |

FreeSQL is a learning/prototyping environment, not a production hosting guarantee. Oracle documentation reports a 10 MiB quota in one November 2026 example; your own allowance may differ. Store no large evidence binaries in Oracle; keep small metadata and synthetic statistics. Do not assume DBA privileges or server configuration access. Keep a reproducible export and local Oracle fallback. Test actual privileges before reporting a feature as supported. Application role checks do not substitute for a required DCL demonstration.

References (checked 29 December 2026):
- Oracle FreeSQL official overview: https://www.oracle.com/database/technologies/oracle-free-sql/
- Oracle official FreeSQL Python connection guide: https://docs.oracle.com/en/database/oracle/agent-memory/26.11/guide/run-freesql.html
- Oracle developer connection example: https://www.thatjeffsmith.com/archive/2026/09/config-sqlcl-mcp-with-codex-and-freesql/

## 20. Two-person work division and collaboration
### 20.1 Ownership matrix
| Work package | Member A - Ashar | Member B - teammate |
|---|---|---|
| Requirements and modeling | Leads ERD/EERD, schema, normalization | Reviews Mongo design, screen and query requirements |
| Oracle | Owns migrations, seed, constraints, views, PL/SQL, transactions | Tests on own schema; contributes approved report SQL files |
| SQL retrievals | Q01–Q24 | Q25–Q48, using frozen schema contract |
| MongoDB | Reviews Oracle ID linkage and outbox | Owns collections, validators, seed, Q49–Q60, aggregation and sync consumer |
| Backend | App skeleton, auth, Oracle services, registration, matches, disputes, payout | Mongo repository, report APIs, query catalog/runner and analytics integration |
| Frontend | Login, organiser workflows, registration, competition and disputes | Shared layout, player/sponsor screens, finance reports, dashboard, Query Center |
| Testing and report | Integrity/concurrency tests, ERD/EERD, SQL and normalization chapters | Mongo/API/UI tests, report screenshots, GUI and analytics chapters |
| Final integration | Owns final migration execution and Oracle environment | Owns GUI/Mongo integration verification and demo checklist |

Both members write their own module documentation and test cases. This is a proposed division; swap responsibilities only by agreement. The original catalog Q01–Q60 remains authoritative for query descriptions.

### 20.2 Separate computer workflow
Use one private GitHub repository. Keep `main` stable; each member creates feature branches, for example `a/oracle-schema`, `a/competition-api`, `b/mongo-reports`, `b/frontend-query-center`. Pull main before work, commit small changes, push, open pull request, have the other member review and merge. Never exchange full project ZIPs as the normal workflow. No credentials in Git. If GitHub is unavailable, use versioned patches rather than overwriting the other's files.

Both run the complete Oracle migration and deterministic seed scripts in their own FreeSQL schemas, using identical schema version and logical IDs. Both run separate MongoDB development databases seeded from the same versioned dataset. Neither person's dev rows automatically appear in the other's schema. Share code and scripts, not account passwords. When testing the full app locally, each backend points at its own Oracle and MongoDB; each frontend uses its own backend URL.

A owns the migration sequence and changes to shared table/column names. B owns Mongo collection contracts and shared frontend components. Both approve breaking changes to IDs, API payloads, statuses and money types. Each query file belongs to its assigned author. Keep one API router per domain and one page per feature to avoid editing the same files simultaneously. Shared files (app entry, routes, dependencies, seed ID manifest) require review before merging. Maintain migration version and deterministic seed ID mapping in docs; never manually copy development records to the final database.

### 20.3 When to work together / on one computer
| Task | Separate computers? | Coordination |
|---|---|---|
| FreeSQL account and connection setup | Yes | Both run smoke tests |
| Requirements, ERD/EERD and API contract | Yes | Joint review and sign-off before schema work |
| SQL and MongoDB development | Yes | Independent schemas/databases; same seed version |
| Backend and frontend coding | Yes | Feature branches and documented API contracts |
| Schema migration merge | Yes | A applies reviewed migrations in order; B checks compatibility |
| Final integrated app | One designated environment recommended | A's computer is proposed; B can test via browser or screen share |
| Concurrency demo | One shared test schema, two sessions | Can be on one or two computers; use authorized connections, not shared account passwords |
| Final screenshots and viva | One consistent demo dataset recommended | Both verify results against same Oracle/Mongo state |

No physical co-location is mandatory. The final integrated environment must be logically unified: one backend, one Oracle schema, one Mongo database. It may run on Ashar's laptop with both members present or remotely coordinated. B does not need Ashar's Oracle password; A runs the integration backend and B can review the GUI via a permitted local network or screen share. Do not expose database credentials or backend publicly for convenience.

## 21. Integration runbook and Codex handoff
1. Both approve schema, API contract, query identifiers and seed manifest. A tags the first stable schema version; B builds only against that version.
2. Merge reviewed migrations and backend modules, then Mongo/report modules, then GUI feature branches. Resolve conflicts jointly; run tests after each merge.
3. On the integration computer, clone the latest main into a clean folder. Set private `.env` to the chosen FreeSQL schema and MongoDB database. Install pinned backend/frontend dependencies. Apply ordered Oracle scripts and Mongo collection/seed scripts once in an empty designated integration environment; verify counts and matching IDs. Never run destructive reset on an existing schema without approval.
4. Start MongoDB (if local), then FastAPI (`uvicorn app.main:app --reload` from backend, assuming that entrypoint is implemented), then React (`npm install` and `npm run dev` from frontend, or documented pinned install command). Check `/api/health` for both databases. Actual commands must be recorded in README after implementation.
5. Execute a live vertical slice: create tournament via GUI, register team, confirm fee, retrieve entries, verify a match, resolve dispute and finalize, record payout. Compare Oracle worksheet rows with GUI output. Insert valid Mongo telemetry and rerun analytics; output must change. No mock operational data.
6. Run full catalog and negative tests; record query ID, parameter values, expected/actual rows, execution time and pass/fail. Test last-slot concurrency with two connections and failed transaction rollback. Export scripts and logical data, test clean restoration, and capture screenshots from the unified dataset.
7. Tag the final Git commit, assemble report and contribution table, save offline backup and rehearse viva. Both members must understand the cross-database workflow.

**Codex instruction (updated):** Use this v2 specification, including sections 19–21, as the controlling plan. First create the shared schema/API contracts, migration manifest and FreeSQL connectivity probe. Prepare `.env.example` with placeholders only. Do not install a local Oracle server unless the user approves the fallback. Do not assume FreeSQL privileges or run destructive operations. Produce separate task checklists for A and B, respect ownership boundaries and ensure every GUI retrieval uses a real API and database. Report untested connections as blockers, not successes. Keep the existing 60-query catalog and all original acceptance tests. Final integration is on one designated environment, not a merge of two live schemas.
