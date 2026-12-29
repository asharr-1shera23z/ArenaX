# ArenaX backend API contract and endpoint plan

Proposed contract for review after both database owners accept Oracle-to-MongoDB parity. Endpoints below are planned. Oracle owns competition, finance and assigned officials. MongoDB owns telemetry, case evidence and versioned reporting snapshots. See the [integration contract](contract.md), [query catalog](../query_catalog.md) and [Oracle mapping](../design/eer_to_relational_mapping.md).

## Conventions

- Base path `/api/v1`. JSON requests and responses. Use the existing positive integer Oracle IDs without remapping. Encode timestamps as UTC RFC 3339 strings. Monetary API values are integer PKR paisa, including event fees, receipts, refunds and amounts shown in reports. Convert exactly at the Oracle boundary.
- Public endpoints return published events and finalized results. Every other endpoint checks authenticated identity, application role and ownership or assignment of the target record. Derive the actor from the authenticated session. A caller may supply a resource ID, never a trusted actor ID. Keep passwords, private evidence, payment references and internal actor details out of public projections.
- List results use `items` and `nextCursor`. Cursor keys come from explicit stable ordering including a unique tie-breaker. Filters and report versions are part of the cursor context. Cap page sizes server-side.
- JSON errors use `{"error":{"code":"CAPACITY_FULL","message":"No places remain","requestId":"..."}}`. Use 400 for malformed input, 401 for absent or invalid credentials, 403 for disallowed actions, 404 for missing or concealed resources, 409 for domain conflicts and stale state, 422 for field validation and 503 for unavailable databases. Map known Oracle errors to domain codes. Unexpected failures return a request ID. Keep raw Oracle errors in private diagnostics.
- Own one Oracle transaction per mutating request. Commit after result validation and roll back on failure. A confirmed receipt retry uses its stable reference. Commands without an established replay guarantee require a persisted request identity or idempotency design review before clients may retry them automatically. Setup database roles and application roles are independent.

## Planned endpoints

| Method and path | Request → response | Access and data |
| --- | --- | --- |
| POST `/auth/signup`, POST `/auth/login`, GET `/me` | Signup/login fields → authenticated session. Profile → user ID and assigned roles | Registration starts with ordinary player access. Never grant privileged roles from caller input. Review auth and session design before wiring these endpoints. |
| GET `/tournaments`, GET `/tournaments/{eventId}` | Published-event filters → public event summary | Public. Oracle tournament data. |
| POST `/tournaments`, PATCH `/tournaments/{eventId}` | Name, game title, modality, format, entry type, roster size, capacity, fee, deadline, start → event | Organiser acting for own event. Validate allowed edit states and server-authorized publication. |
| POST `/tournaments/{eventId}/registrations` | `competitorId` → pending entry | Registered player or authorized captain. Apply Oracle open and fee-snapshot rules. Use the unique event/competitor key on replay. |
| GET `/tournaments/{eventId}/registrations` | Status, cursor → entries and roster counts | Organiser sees own event. A participant sees own entry. Public only via preapproved aggregate. |
| POST `/tournaments/{eventId}/registrations/{registrationId}/confirm` | `amountPaisa`, `receiptReference` → confirmed entry | Event organiser. `ARENA.confirm_registration` owns row locking, eligibility and receipt rules. |
| POST `/tournaments/{eventId}/seed` | Empty body → generated stages, slots and match IDs | Event organiser. `ARENA.lock_and_seed`. Treat already-seeded as a state conflict unless persisted retry handling is added. |
| GET `/tournaments/{eventId}/bracket`, GET `/matches/{matchId}` | Stage/round filters → slots, links, game scores and allowed results | Published bracket may include unfilled slots with a null registration ID. Only show finalized result data publicly. |
| PUT `/matches/{matchId}/slots/{slotNo}/check-in`, PUT `/matches/{matchId}/games/{gameNo}` | Check-in or score pair → current slot or game | Authorized participant or official according to the workflow. Enforce assigned officials, valid best-of sequences and mutable match states. Review service checks before using direct owner DML. |
| POST `/matches/{matchId}/verify` | Independent reviewer identity and notes → result revision | Assigned and independent official participants. `ARENA.verify_result`. Review two-party authorization before enabling submission of a reviewer ID. |
| POST `/matches/{matchId}/disputes`, POST `/disputes/{caseId}/decision` | Reason or verdict and notes → case state | Affected captain/solo participant or independent referee as appropriate. `ARENA.file_case` and `ARENA.decide`. Evidence metadata remains separately authorized. |
| POST `/matches/{matchId}/finalize` | Empty body → official result and next slot | Event organiser. `ARENA.finalize_match`. Enforce dispute window, pending cases and event ownership. |
| GET `/tournaments/{eventId}/finance`, POST `/tournaments/{eventId}/payouts` | Payout placement, recipient registration and receipt → recorded payout | Owner/authorized finance access. Oracle views and `ARENA.record_payout`. ArenaX records payouts. |
| GET `/matches/{matchId}/telemetry`, GET `/disputes/{caseId}/evidence` | Revision or case ID → authorized MongoDB projection | Check authoritative IDs, roster participation, revision and scope in Oracle. Stream sensitive files through authorized access. |
| POST `/queries/{queryId}/run` | Typed `filters` and optional approved version → `columns`, `items`, pagination | Fixed Q01–Q48 SQL and Q49–Q60 MongoDB catalog. Allowlist per-query filters and role/ownership. Prevent access scopes from being bypassed through reporting. |
| GET `/reports/integration-status` | Expected snapshot version → latest verified version and comparison state | Admin/integration only. Publish a snapshot for reads after exact document and all three parity checks succeed. |

## Example boundary records

`TournamentSummary` uses `{"eventId":56,"status":"OPEN","capacity":4,"confirmedCount":0,"feePaisa":100000}`.
`RegistrationConfirmation` uses `{"registrationId":561,"eventId":56,"status":"CONFIRMED","amountPaisa":100000,"rosterCount":5}`.
`MatchSlot` uses `{"slotNo":2,"registrationId":null}` before advancement.
`OfficialResult` uses `{"matchId":11,"revisionNo":1,"winnerRegistrationId":11}`.
`SnapshotStatus` includes `version`, `state` and the three comparison booleans. The version is the one issued by the migration command.

## Implementation gates

1. Agree on the published permission matrix, report serialization and final endpoint names. Approve migration parity and the private authentication/session design.
2. Build Oracle write and rollback tests before public routes. Cover one confirmation, a full tournament, wrong-owner access and idempotent replay.
3. Validate the result lifecycle and report projections. Test an unfilled slot, wrong-match winner, open dispute, correction and payout eligibility.
4. Connect MongoDB reads and evidence after Oracle ID, authorization and snapshot checks. Test no verified version, stale version and database unavailability.
