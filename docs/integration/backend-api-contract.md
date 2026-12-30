# ArenaX backend API contract

Base path `/api/v1`. API fields use snake_case except the resource pagination field `nextCursor` and error field `requestId`. Oracle is authoritative for identity, competition and finance. MongoDB stores telemetry, activity, case evidence metadata and verified versioned Oracle projections.

- [Complete route index](backend-routes.md) and [OpenAPI specification](backend-openapi.json)
- [Frontend handoff and permission matrix](frontend-handoff.md)
- [All 60 query mappings](backend-query-mapping.md)
- [Setup, demo identities and test commands](../../backend/README.md)

## Implementation

| Module | Boundary |
| --- | --- |
| db and main | Oracle pool, request-scoped transactions, managed MongoDB client, CORS, health, request IDs and structured errors |
| auth and admin | Oracle signup and login, Argon2id passwords, revocable local sessions, live roles and status, privileged role delegation |
| resources and people | Public discovery and scoped master data, draft CRUD, roster membership, invitations, eligibility and bans |
| competition and desks | Publication, cancellation, entry and receipt workflow, bracket, scoring, two-person verification, assigned case review, guarded finalization and master-detail reads |
| finance and integrity | Owner ledger, sponsorship, ticket and refund bounds, ARENA payout, immutable history, audit and authorized evidence metadata |
| telemetry, queries and reports | Verified Oracle relationship checks before Mongo writes, 60 approved retrievals, live chart data, integration verification and administrator synchronization |

One Oracle unit of work commits successful mutations and rolls back errors. Critical tournament operations use the existing ARENA package. Confirmation locks the tournament, relevant team and lineup to coordinate with roster and ban writes through the API. Evidence metadata uses a guarded case lock while MongoDB writes. Synchronous cross-store operations have independent consistency and retry boundaries. There is no distributed transaction. See the [store contract](contract.md).

## Actual verification on Ashar's PC

The localhost server served health and Swagger. Public totals were 56 visible tournaments, 105 players, 20 active teams and 170 finalized matches. The test client executed all Q01–Q48 on Oracle and Q49–Q60 on MongoDB. It exercised signup, login, logout, role denial, typed filter validation, all four CRUD resources, FK-protected deletion, a duplicate-free receipt retry, refunds, seeding, independent verification, case review, finalization and payout. Workflow tests changed only an uncommitted test event's deadline and dispute clock to exercise timed transitions.

Additional desk tests verified invitations, role changes, account disabling, rollback-only UPDATE, ticket capacity, sponsorship and pending-entry withdrawal. A four-slot tournament showed one confirmation and 100,000 paisa in gross receipts after its first payment. Draft cancellation succeeded and cancellation with an outstanding receipt returned 409. A uniquely named disposable MongoDB database held writes for synchronization, drift detection, telemetry and case evidence. The currently published 56/229 version was revalidated read-only. The five working MongoDB collections retained 447 documents, and all 4,194 visible Oracle rows matched the saved baseline across 35 tables.

## Scope and dependencies

- Single-elimination uses the existing ARENA package. League scheduling and final standings use the same Oracle tables and caller-owned transactions. Referee review, finalization and payouts continue to use the existing package. See the [league contract and verification](technical-finalization.md).
- Evidence API records and reads metadata. File upload, storage credentials and file streaming need a private object-storage integration. ArenaX records receipts, refunds and payouts. It does not transfer money.
- Organizer cancellation applies before bracket start and requires an empty outstanding ledger. Paid-event cancellation and associated refund policy need a separate workflow. Ordinary scheduling and results are independent of cancellation.
- Development uses loopback, one server process, in-memory sessions and local throttling. A hosted deployment would need HTTPS, persistent shared session/rate limits, a deployment secret strategy and a scoped DB principal appropriate for that environment.
- Other pending coursework includes disposable Oracle restore, committed last-slot concurrency, two-reader grants, true before/after DDL plans, second-machine recovery and original normalization artifacts. See the [web application](application-web.md) for the frontend implementation and site boundaries.

Security design references include the [FastAPI authentication guide](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) and [OWASP session guidance](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
