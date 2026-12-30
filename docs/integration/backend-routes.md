# ArenaX API route index

Request bodies, parameters and typed examples are described in the [frontend handoff](frontend-handoff.md) and [OpenAPI](backend-openapi.json).

## Service

| Method and route | Operation |
| --- | --- |
| `GET /api/v1/health` | Health |

## Identity

| Method and route | Operation |
| --- | --- |
| `POST /api/v1/auth/signup` | Signup |
| `POST /api/v1/auth/login` | Login |
| `GET /api/v1/me` | Me |
| `POST /api/v1/auth/logout` | Logout |

## Operational desks

| Method and route | Operation |
| --- | --- |
| `PATCH /api/v1/me` | Profile |
| `GET /api/v1/me/competitors` | My Competitors |
| `GET /api/v1/referees` | Referees |
| `GET /api/v1/matches/{mid}/desk` | Match Desk |
| `GET /api/v1/me/disputes` | Cases |
| `POST /api/v1/demonstrations/retire-unused-teams` | Demo Retirement |

## Discovery and management

| Method and route | Operation |
| --- | --- |
| `GET /api/v1/game-titles` | Listing Game Titles |
| `POST /api/v1/game-titles` | Create Game Titles |
| `GET /api/v1/game-titles/{record_id}` | Detail Game Titles |
| `PUT /api/v1/game-titles/{record_id}` | Replace Game Titles |
| `PATCH /api/v1/game-titles/{record_id}` | Patch Game Titles |
| `DELETE /api/v1/game-titles/{record_id}` | Delete Game Titles |
| `GET /api/v1/venues` | Listing Venues |
| `POST /api/v1/venues` | Create Venues |
| `GET /api/v1/venues/{record_id}` | Detail Venues |
| `PUT /api/v1/venues/{record_id}` | Replace Venues |
| `PATCH /api/v1/venues/{record_id}` | Patch Venues |
| `DELETE /api/v1/venues/{record_id}` | Delete Venues |
| `GET /api/v1/me/teams` | My Teams |
| `GET /api/v1/me/teams/{record_id}` | My Record Teams |
| `GET /api/v1/teams` | Listing Teams |
| `POST /api/v1/teams` | Create Teams |
| `GET /api/v1/teams/{record_id}` | Detail Teams |
| `PUT /api/v1/teams/{record_id}` | Replace Teams |
| `PATCH /api/v1/teams/{record_id}` | Patch Teams |
| `DELETE /api/v1/teams/{record_id}` | Delete Teams |
| `GET /api/v1/me/tournaments` | My Tournaments |
| `GET /api/v1/me/tournaments/{record_id}` | My Record Tournaments |
| `GET /api/v1/tournaments` | Listing Tournaments |
| `POST /api/v1/tournaments` | Create Tournaments |
| `GET /api/v1/tournaments/{record_id}` | Detail Tournaments |
| `PUT /api/v1/tournaments/{record_id}` | Replace Tournaments |
| `PATCH /api/v1/tournaments/{record_id}` | Patch Tournaments |
| `DELETE /api/v1/tournaments/{record_id}` | Delete Tournaments |
| `GET /api/v1/platform` | Platform |
| `GET /api/v1/featured` | Featured |
| `GET /api/v1/players` | Players |
| `GET /api/v1/players/{player_id}` | Player |

## Players and teams

| Method and route | Operation |
| --- | --- |
| `POST /api/v1/teams/{team}/activate` | Activate |
| `GET /api/v1/teams/{team}/roster` | Roster |
| `POST /api/v1/teams/{team}/invites/{player}` | Invite |
| `POST /api/v1/teams/{team}/join` | Join Team |
| `DELETE /api/v1/teams/{team}/roster/{player}` | End Membership |
| `GET /api/v1/me/eligibility` | Eligible |
| `POST /api/v1/players/{player}/bans` | Ban |

## Competition

| Method and route | Operation |
| --- | --- |
| `POST /api/v1/tournaments/{event}/publish` | Publish |
| `POST /api/v1/tournaments/{event}/cancel` | Cancel |
| `POST /api/v1/tournaments/{event}/registrations` | Register |
| `GET /api/v1/tournaments/{event}/registrations` | Registrations |
| `POST /api/v1/tournaments/{event}/registrations/{rid}/confirm` | Confirm |
| `POST /api/v1/tournaments/{event}/registrations/{rid}/withdraw` | Withdraw |
| `POST /api/v1/tournaments/{event}/seed` | Seed |
| `POST /api/v1/tournaments/{event}/settle` | Retry league settlement |
| `GET /api/v1/tournaments/{event}/bracket` | Bracket |
| `GET /api/v1/tournaments/{event}/prizes` | Published prize allocations |
| `GET /api/v1/tournaments/{event}/leaderboard` | Standings |
| `GET /api/v1/matches/{mid}` | Match Detail |
| `PUT /api/v1/matches/{mid}/referees/{referee}` | Assign |
| `PUT /api/v1/matches/{mid}/slots/{slot}/check-in` | Check In |
| `PUT /api/v1/matches/{mid}/games/{game}` | Score |
| `POST /api/v1/matches/{mid}/submit` | Submit |
| `POST /api/v1/matches/{mid}/verify` | Verify |
| `POST /api/v1/matches/{mid}/disputes` | Dispute |
| `POST /api/v1/disputes/{case_id}/decision` | Decision |
| `PUT /api/v1/disputes/{case_id}/reviewer/{referee}` | Choose Reviewer |
| `POST /api/v1/matches/{mid}/finalize` | Finalize |

## Match desk and integrity

| Method and route | Operation |
| --- | --- |
| `PUT /api/v1/matches/{mid}/schedule` | Schedule |
| `POST /api/v1/matches/{mid}/incidents` | Incident |
| `GET /api/v1/disputes/{case_id}` | Case |
| `GET /api/v1/disputes/{case_id}/evidence` | Evidence |
| `POST /api/v1/disputes/{case_id}/evidence` | Add Evidence |
| `GET /api/v1/matches/{mid}/history` | History |
| `GET /api/v1/audit` | Audit History |

## Finance

| Method and route | Operation |
| --- | --- |
| `GET /api/v1/tournaments/{event}/finance` | Finance |
| `POST /api/v1/tournaments/{event}/payments/{payment}/refunds` | Refund |
| `POST /api/v1/tournaments/{event}/allocations` | Allocate |
| `POST /api/v1/tournaments/{event}/payouts` | Payout |
| `POST /api/v1/tournaments/{event}/tickets` | Sell Ticket |
| `POST /api/v1/sponsorships` | Sponsor |
| `POST /api/v1/tournaments/{event}/sponsorships/{funding}/approve` | Approve |

## Dashboards and integration

| Method and route | Operation |
| --- | --- |
| `GET /api/v1/dashboard` | Dashboard |
| `GET /api/v1/analytics/performance` | Performance |
| `GET /api/v1/me/activity` | Activity |
| `GET /api/v1/matches/{mid}/telemetry` | Telemetry |
| `GET /api/v1/reports/integration-status` | Integration Status |
| `POST /api/v1/reports/synchronize` | Synchronize |

## Telemetry

| Method and route | Operation |
| --- | --- |
| `POST /api/v1/matches/{mid}/telemetry` | Capture |

## Academic Query Center

| Method and route | Operation |
| --- | --- |
| `GET /api/v1/queries` | Query Catalog |
| `POST /api/v1/queries/{qid}/run` | Run Query |

## Administration

| Method and route | Operation |
| --- | --- |
| `POST /api/v1/admin/users/{target}/roles` | Grant |
| `GET /api/v1/admin/users` | Accounts |
| `PUT /api/v1/admin/users/{target}/status/{status}` | Account Status |
