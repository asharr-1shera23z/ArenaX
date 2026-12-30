# ArenaX web architecture and frontend routes

For the page-by-page walkthrough and role entry points, see [Explore ArenaX](website-navigation.md).

Vite serves React and TypeScript. React Router separates public and signed-in screens and loads the application desks on demand. TanStack Query attaches AbortSignal to reads, caches by public/private scope, and refreshes affected screens after a successful action. TanStack Table handles table sorting. Recharts renders real aggregations with semantic chart colors. Motion handles page and reveal transitions. Native dialogs provide keyboard focus handling. Theme selection is applied before React starts and persisted locally.

The `/api/v1` proxy serves the existing FastAPI application. Bearer tokens live in memory, are cleared after a 401 or sign-out, and are never embedded in URLs. Backend role and ownership checks enforce permissions. Oracle remains authoritative for official state and ledger records. MongoDB serves telemetry, evidence metadata and versioned projections. Financial values received in paisa are formatted as PKR for presentation.

| Frontend screen | Data and operations |
| --- | --- |
| `/` | `/platform`, `/featured`, recent `/tournaments` and `/game-titles` |
| `/tournaments`, `/tournaments/:id` | Search, game/status/format filters, keyset pagination, published event detail, confirmed capacity, prize amounts, stages, slots, links, results and registration |
| `/matches/:id` | Official game scores, finalized MongoDB telemetry, participant actions for accessible slots and dispute window |
| `/teams[/:id]`, `/players[/:id]` | Public search, detail, roster and invite acceptance |
| `/login`, `/signup`, `/app/profile` | Oracle login/signup, logout, display-name changes and eligibility |
| `/app`, `/app/analytics` | Role-scoped Oracle charts and summary, assigned matches, sponsor funding, MongoDB performance and player activity |
| `/app/teams[/:id]` | Owner-scoped CRUD, activation, invitations and membership ending |
| `/app/events[/:id]` | Owner-scoped tournament CRUD, publication, cancellation, registration desk, receipt confirmation, seeding and match links |
| `/app/matches/:id`, `/app/cases[/:id]` | Referee assignments, scheduling, scores, submission, independent verification, incidents, case reviewers, decisions, revision history and evidence metadata |
| `/app/finance[/:id]` | Event finance, payments, bounded refunds, allocations, payouts, recorded ticket sales and sponsorship approval |
| `/app/games`, `/app/venues` | Administrator listing, view, create, edit, delete and FK conflict handling |
| `/app/query` | The [60 fixed query mappings](backend-query-mapping.md), approved definitions, filters, measured results, pagination, and page CSV export. Subquery UPDATE runs separately inside a rollback. |
| `/app/integration`, `/app/admin` | Live health, pinned snapshot, parity checks, synchronization, account status, roles, bans and audit |

## Application boundaries

- Event Studio generates single-elimination brackets or round-robin league fixtures. League rounds and provisional or official standings are available on the public event screen. League prize payouts follow the existing finance workflow. See the [league rules and verification](technical-finalization.md).
- The integrity desk accepts metadata for a file already held privately. Binary transfer requires an authorized storage service.
- Public information excludes private ledgers, addresses and underlying evidence files. The product records payments and payouts. External payment processing is outside the project scope.
- Keep the disposable Oracle restoration, committed last-slot race, two-reader roles, true pre/post-index DDL evidence, second-computer recovery and original normalization source artifacts pending.

## Browser verification

Microsoft Edge exercised six viewport widths from 390 px to 1920 px, dark and light theme persistence, mobile navigation, actual tournament discovery, public prizes and bracket zoom. Protected requests used the actual FastAPI application and live database engines with Oracle writes isolated in a rollback-only transaction. All four GUI CRUD families and all 60 Query Center retrievals executed successfully. Finance, analytics, integration, and signup-to-receipt browser tests passed. The receipt scenario showed PKR 1,000 gross and one of four slots confirmed. This complements the existing API-level match finalization and dispute verification. Private screenshots and test outputs are stored under `evidence/`.

## Brand assets

The project uses the matching `ArenaX Chrome Emblem in Purple Nebula.png` from Ashar's Downloads as the approved artwork. The original filename is preserved in provenance and the project copy is `frontend/public/brand/arenax-logo.png`. `cinematic.webp` is an optimized rendition for authentication. `emblem.png` is a compact crop with transparency for the favicon and dark navigation. `emblem-light.png` recolors that crop for light surfaces. The ArenaX wordmark pairs with the cropped emblem in navigation. The landing photo is original generated promotional artwork, stored as local desktop and mobile WebP. Inter Variable and Space Grotesk Variable come from Fontsource packages. Both are available under the SIL Open Font License.
