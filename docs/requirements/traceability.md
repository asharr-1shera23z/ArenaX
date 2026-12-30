# Requirements, assumptions and decisions · 1.0

ArenaX serves a medium-size esports organiser running online and venue events. The study target is Toornament, a competition management platform for organisers and participants. The following observations support the design. They do not establish that Toornament uses the ArenaX schema or policies.

| Observation | Public evidence | ArenaX response |
|---|---|---|
| O01 Entry intake can be enabled. O02 It can have a closing date. O03 Organisers can limit intake. | [Registration management](https://help.toornament.com/organizer/manage-your-registrations) | BR05–08 add atomic confirmation |
| O04 Registration exports can be restricted by state. O05 Participant and registration lists can be exported separately. | [Export workflow](https://help.toornament.com/organizer/export-your-participants-and-registrations) | Q05, Q41, Q44 distinguish applications and accepted entrants |
| O06 Check-in may be required before play. | [Check-in](https://help.toornament.com/participant/check-in) | Require both slot timestamps before verification |
| O07 Reporting is configurable. O08 The opposing participant may contest a report. O09 Validation pauses pending review. O10 An administrator can decide or replace the report. O11 A participant cannot contest the administrator's decision there. | [Match reporting](https://help.toornament.com/match/participant-match-reporting) | BR13–16 assign independent officials. ArenaX permits a new case on a new revision |
| O12 Participants can attach screen captures to reports. | [Play matches](https://help.toornament.com/participant/play-your-matches) | Evidence metadata in MongoDB |

## Functional and rule traceability

Each row gives the responsible actor and future screen, database boundary and an acceptance check. Tests are specifications unless listed as executed in the tracker. Enforce writes through the package for its operations. An owner doing arbitrary direct DML can bypass procedural guarantees. No API identity is inferred from an actor ID.

| Rule | Actor and operation | Implementation and acceptance check |
|---|---|---|
| BR01 | Admin / profile, unique identity | users.email and players.gamer_tag lower-case unique. Reject duplicate and mixed case |
| BR02 | Captain / team, history | roster_memberships active pair index rejects second open tenure. Validate historical interval overlap in future service |
| BR03 | Captain / team, leadership | uq_captain rejects two. confirm_registration requires one. Activation service must prevent zero |
| BR04 | Captain / roster, eligible lineup | Full accepted active membership, active accounts and no current player_bans. Test suspended member and missing fifth player |
| BR05 | Player / apply, single entry and lineup | registrations UQ and registered_roster UQ. Reject repeat team and shared player |
| BR06 | Organiser / desk, correct entrant | competitors XOR and confirmation branch. Solo into TEAM fails. Future application precheck |
| BR07 | Organiser / capacity, valid intake | tournaments checks, ax_apply, confirm_registration locks event. Race for last slot |
| BR08 | Finance / receipts, exact payment | Confirm snapshot and unique reference in caller transaction. Bad fee and duplicate receipt roll back |
| BR09 | Captain / lineup, freeze | ax_roster blocks post-confirmation change. No disqualification rewrite |
| BR10 | Organiser / bracket, event consistency | stages FK, ax_slot. Reject entry 11 in match 556 |
| BR11 | Organiser / progression | Distinct slot entrants and ax_link forward rounds. Reject cycle |
| BR12 | Referee / scorecard | match_games checks and verify_result. Reject tie, incomplete and post-clinch games |
| BR13 | Referee / review | paired assignment FKs, different submitter and verifier, no participating player. Service checks wider affiliations |
| BR14 | Captain or solo / case | file_case checks frozen role, single open case and 30-minute window. Reject spectator and late case |
| BR15 | Organiser / advance | finalize_match serializes event, checks deadline and unresolved cases. Retry fills slot only once |
| BR16 | Reviewer / corrections | decide requires an unassigned referee outside both lineups. Preserve match_results and game_history. Reject edits. Evidence availability and reviewer authorization remain service checks |
| BR17 | Finance / awards | record_payout checks completed event and cases, allocation amount and rank FKs. Wrong place or second receipt fails |
| BR18 | Finance / ledger | positive receipt and refund, nonnegative fee and ticket. Q38 subtracts rebates. Cumulative refund limit needs locked payment validation before service release |
| BR19 | Organiser / venue | modality check enforces exclusive required fields. Reject LAN with missing venue |
| BR20 | Ticket desk / admission | ticket_capacity domain only. Future locked sale must require LAN and reject oversell beyond venue or event capacity |
| BR21 | Sponsor / funding | sponsor_users maps access. Q22 bind must be derived from future authenticated scope. Reject other sponsors |
| BR22 | Admin / telemetry | snapshot integrity and fixture cross-check. Future authorized uploads must validate Oracle participants, revisions and cases |
| BR23 | Admin / history | FKs restrict parent deletion and immutable triggers protect revisions. No public base grants. Future service uses cancellation or deactivation for history |
| BR24 | Admin / audit | Package writes append-only actor, target, operation and time. Future service must cover other sensitive writes and propagate request correlation |

## Non-functional decisions

- Captains want editable teams. Officials require stable competitors. Freeze at confirmation even before global lock. Require a full accepted team, no reserve selection. No assumed age cutoff. Concurrent roster edits, bans and confirmation must eventually share a lock protocol. League standings use finalized results and [published tie-breaks](../integration/technical-finalization.md). Forfeits, live payment processing and post-final corrections remain outside the current scope.
- Public visitors need results without contact or financial details. Expose V_PUBLIC_RESULTS only. Finance sees payout and revenue views. Users log in through a future password-hashing service. Null hashes cannot log in. Keep schema owners private and scope any EXECUTE grant to a trusted identity-checking service. Bind all user filters and allowlist report IDs. Require separate role and negative access tests.
- Prefer keyed facts over duplicated totals. The roster and case exceptions are in normalization. Lock contention on a hot event is acceptable to prevent overselling. Oracle enforces the official outcome. Mongo embeds variable statistics to avoid one nullable column per metric. This adds reconciliation work.
- ax_discovery filters status/deadline, ax_capacity counts confirmed entries, ax_rounds groups stage progress, ax_cases checks unresolved reviews and ax_ledger locates a receipt. Indexes accelerate selective reads at storage and write cost. Capture plans before and after on identical rows. Small tables may scan both times.
- Target common local reports under two seconds. Measure at least three warm executions with identical filters and report median, dataset and client separately. Test persistence on restart, rollback on failure, restore from a second copy, explicit sync failure and no private evidence in logs.

## Backend and GUI traceability

The [backend implementation report](../integration/backend-api-contract.md) records live HTTP tests. The [application route and API mapping](../integration/application-web.md) links each implemented GUI workspace to its database boundary.

| Rubric requirement | Current application evidence | Remaining GUI evidence |
| --- | --- | --- |
| At least four CRUD entities | Oracle-backed route tests for game titles, venues, teams and tournaments. Protected FK deletion exercised. | Render the four management screens and demonstrate against real data. |
| Master-detail and atomic transaction | Event registration list and ARENA confirmation. Tested safe retry, bad fees, refunds and rollback. | Show a tournament, its entries and a selected receipt workflow. |
| Role controls and error handling | Oracle-backed authentication, ownership and negative HTTP tests. | Verify public, player, organiser, referee and administrator screens and their denial states. |
| Filters and reporting | Search and filter endpoints, 60 observed query integrations and chart-ready data. | Demonstrate filtered tables, dashboards, export and separate rollback-only SQL demonstration. |
| Two stores | Verified snapshot parity and isolated synchronization and drift tests. | Display source and snapshot state in the integration screen. |

Authenticated organiser and referee dashboards use different permissions. Plan full POST, GET, PATCH and DELETE for /api/teams, /api/tournaments, /api/venues and /api/game-titles, restricted to unreferenced drafts or unused master rows on delete. Registration plus frozen lineup and payment is the atomic master-detail screen. Team search uses Q03, event filters Q02. Reports use Q31, Q45 and Mongo Q55. Use keyboard navigation, responsive forms, pagination, empty/error states, clear duplicate and FK messages, and role-specific denial. No SQL text supplied by clients. See the query catalog for all endpoints.
