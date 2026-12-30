# Explore ArenaX

Open the [hosted website](https://arenax-th7n.onrender.com) or follow the [local startup guide](../../frontend/README.md). Start on the public homepage, then use [Sign in](https://arenax-th7n.onrender.com/login) to enter the workspace. Use approved demo logins. The existing hosted player and admin credentials are in Ashar's local, Git-ignored `.env.cloud-demo`. Other demo labels and private provisioning are documented in the [backend runbook](../../backend/README.md). Hosted signup is closed. Login determines roles from Oracle, and the workspace shows the sections available to that account.

## Roles

| Role | Where to start | Main actions |
| --- | --- | --- |
| Visitor | Home, Tournaments, Teams, Players | Browse published competitions, entrants, schedules, results and prizes. Switch the theme from the header. |
| Player | Overview, My teams, Profile | Inspect eligibility, create or join teams, enter events, check in for accessible matches and file disputes within the allowed window. |
| Organiser | Event Studio, Finance | Create and publish owned tournaments, confirm entries and receipts, manage fixtures and officials, finalize matches and record finance operations. |
| Referee | Overview → Assigned matches, Integrity desk | Record game scores, submit results, verify as an independent official, report incidents or decide a case when assigned as its reviewer. |
| Sponsor | Overview → Sponsor funding | Submit and review funding requests for registrations. The event owner approves the request in Finance. |
| Admin | Administration, Game titles, Venues, Query Center, Integration | Manage accounts, supported role grants, bans, game and venue records, audit, academic queries and snapshot verification. |

A captain manages the team roster through the player workspace. The invited player accepts from the public team page.

## Pages and workflows

| Screen | What to look for |
| --- | --- |
| [Home](https://arenax-th7n.onrender.com/) and [Tournaments](https://arenax-th7n.onrender.com/tournaments) | Platform totals, featured events and discovery by game, status or format. Event pages have bracket or rounds, schedule, standings, prizes and rules. Select a fixture for its public match detail. |
| [Teams](https://arenax-th7n.onrender.com/teams) and [Players](https://arenax-th7n.onrender.com/players) | Search the public directories and open a profile or roster. In **My teams**, the creator can open an owned team, activate it, invite players and end eligible memberships. |
| **Overview**, **Profile**, **Performance** | Date-filtered dashboard, tournament and match status, receipts, refunds and dispute trend for permitted roles. Player entries, assigned matches and sponsorship appear by role. Profile shows eligibility. Performance uses MongoDB maps, kills, K/D, assists, rounds and player activity. |
| **Event Studio** → **New tournament** | Set the game, format, entry type, capacity, fee and registration deadline. Add draft prize allocations in **Finance**, then publish. A player or captain opens the public event and applies with an eligible competitor. Use **Confirm receipt** in Event Studio for an approved entry. Confirmation freezes the roster. |
| **Event Studio** → **Seed bracket** or **Generate league fixtures** | After the registration deadline, use the format-specific control once eligible entries are confirmed. Single-elimination winners advance through linked slots. The technical release adds round-robin fixtures, provisional standings and settlement after the last verified, finalized result. **Rounds** and **Standings** are on the public tournament page. |
| **Match desk** and **Integrity desk** | The organiser schedules matches and assigns referees. Entrants check in from the public match page. An assigned referee records and submits scores, and a different assigned official verifies. An eligible entrant can file a dispute. The organiser assigns an independent reviewer, who records the decision. Finalization follows the review window. |
| **Finance** | See event receipts, refunds, ticket sales, sponsorship, allocations and payouts. Record the awarded placement, winning registration and receipt reference after the event completes. |
| **Query Center** | Admin-only Q01–Q60. Choose a fixed query, set its parameters, then inspect the source, output columns, result count and elapsed time or export the current page. The rollback demonstration is separate. |
| **Integration** | Admin-only Oracle and Atlas health, current snapshot version and three comparison results. **Refresh checks** is read-only. **Synchronize snapshots** is the write action. Use **Refresh checks** during exploration. |

The [technical handoff](technical-finalization.md) tracks release status and evidence. While PR #9 is pending, use `feature/technical-finalization` with the standard local startup to explore the new league workflow. The hosted site serves the already deployed cloud revision.
