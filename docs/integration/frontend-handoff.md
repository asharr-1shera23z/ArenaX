# Frontend integration handoff

ArenaX exposes JSON under `/api/v1`. Use the [OpenAPI specification](backend-openapi.json), [route index](backend-routes.md) and [query-to-screen mapping](backend-query-mapping.md). The [backend runbook](../../backend/README.md) explains startup, synthetic identities and live test commands.

## Navigation and access

| Navigation | Audience | APIs and interactions |
| --- | --- | --- |
| Home and Discover | Public | `GET /platform`, `/featured`, `/tournaments` for statistics, upcoming open events and paged search. Use `/game-titles` to populate the game filter. |
| Tournament | Public | `GET /tournaments/{id}`, `/{id}/bracket` and `/{id}/leaderboard`. Show registrations through the separate signed-in list. |
| Sign In, Sign Up and Profile | Public, then signed in | `POST /auth/signup` with email, password, display_name and gamer_tag. Sign in and use `GET /me` to build navigation. `PATCH /me` edits display name. |
| Player Home | Player | `GET /dashboard`, `/me/competitors`, `/me/activity` and `/me/eligibility`. Apply through `POST /tournaments/{event}/registrations`. Show a withdrawal action for eligible entries in open events. |
| Team Desk | Team creator/captain and invited players | `/me/teams`, `/teams/{id}/activate`, roster, invite and join routes. Membership removal ends tenure. Published rosters are public. |
| Event Studio | Organiser, own events | `/me/tournaments` for draft and published events. Configure, allocate prizes and publish. Registration list, confirm receipt, seed and cancellation actions have independent error states. |
| Competition Desk | Organiser and assigned referees | Organizer schedules and assigns referees. Frozen captain or solo entrant checks in. Assigned referee records checked-in series and submits. A second assigned referee verifies. Organizer finalizes after the case window. |
| Integrity | Affected player, organiser and assigned independent official | `/me/disputes`, case detail, evidence metadata and revision history. Organiser assigns an independent reviewer. Only that reviewer submits the decision. Display original and later revisions separately. |
| Finance | Organiser, own events | Event finance includes paid/refunded paisa and prize records. Record refunds, ticket sales, allocations and payouts. Sponsors submit funding only for their mapped organization. Event owner approves. |
| Analytics | Signed in | `GET /analytics/performance` returns Valorant kills, K/D and assists, title-specific map counts and Tekken rounds. Personal activity uses `/me/activity`. |
| Administration | Admin | Account controls, bans, audit, academic Query Center and integration status. Query results may include course data outside ordinary actor scope. Keep this entire workspace behind admin access. |

### Authentication flow

`POST /auth/login` sends `{"email":"player@demo.arenax.invalid","password":"<entered privately>"}`. The response contains `access_token`, `token_type: "bearer"` and `expires_in: 3600`. Keep the token in memory and send `Authorization: Bearer <token>`. A refresh or restart may require sign-in. Clear cached private results after logout or authentication failure. Send `POST /auth/logout` before discarding the token. Fetch `GET /me` for the current assigned roles. A captain is a team relationship. Check `/me/competitors` when offering a team application.

## Four CRUD screens

Use Game Titles and Venues for administrators, Teams for player owners and Tournaments for organisers. Each screen has a searchable table, validated creation form, detail panel, partial edit form and deletion confirmation. Use the owner detail routes for drafts. Display agency and dependency messages inline on 409.

| UI action | Method and endpoint | Form and deletion behavior |
| --- | --- | --- |
| Game title management | `GET/POST /game-titles`, `GET/PATCH/PUT/DELETE /game-titles/{id}` | Name and optional publisher. References prevent delete. |
| Venue management | `GET/POST /venues`, `GET/PATCH/PUT/DELETE /venues/{id}` | Name, city and positive capacity. Existing events can prevent reduction or deletion. |
| Team management | `GET /me/teams[/{id}]`, `POST /teams`, `PATCH/PUT/DELETE /teams/{id}` | Name. Draft and unreferenced teams can be deleted by their owner. Activate explicitly before adding roster members. |
| Tournament management | `GET /me/tournaments[/{id}]`, `POST /tournaments`, `PATCH/PUT/DELETE /tournaments/{id}` | Title, modality, capacity, roster, fee, dates and venue or platform. Delete only a draft with no dependent rows. Use publish or guarded cancellation for explicit state changes. |

The registration desk is the master-detail workflow. Load the tournament and entries separately, select a registration, then confirm a receipt with `{"amount_paisa":100000,"reference":"<unique receipt>"}` for PKR 1,000. Keep that reference on a deliberate retry. Refresh both the entry list and finance after success.

## Tables, charts and brackets

- Resource lists accept `search`, `sort=asc|desc`, `limit=1..100` and an optional numeric `cursor`, and return `items` and `nextCursor`. Tournament filters include `status`, `title_id` and `format`. Tournament projections include the confirmed-entry count. The public prizes route shows placement and amount for published events. Reset cursor when search, sort or filters change. Keep independent query cache keys per screen and actor.
- Dashboard sends optional offset-aware `start` and `end` for the half-open event-start interval. Render `statuses` by event status, `capacity_finance` by tournament, `match_statuses` as counts and `dispute_trend` by UTC month. Role-specific fields may be absent. Money values are PKR paisa. Convert only for display. Query Center preserves the original query units, which include PKR decimal values.
- Brackets return separate `stages`, `matches`, `slots` and `links` arrays. Group by stage and round. Draw each link from `source_match_id` to the indicated `target_slot` of `target_match_id`. A null `registration_id` means an unfilled slot. Official winner fields appear only after finalization. Published match details include finalized game scores. The protected match desk exposes checked-in status and current editable game scores.
- Integration states are `UNVERIFIED`, `VERIFIED` and `STALE_OR_DRIFTED`. Show the verified version and comparison counts only when supplied. Use a loading state during revalidation. Refresh after synchronization. Keep live Oracle dashboard data labeled separately from versioned reports.

## Query Center

Load `GET /queries` for approved SQL and MongoDB definitions, display title, purpose, concept, sample filters and screen. Run `POST /queries/{id}/run` with a body such as `{"filters":{"title":"Valorant","mode_name":"LAN"},"offset":0,"limit":25}`. Use the returned `columns` and `items` for the result grid. Show `returned_count`, `total`, `elapsed_ms` and source. Continue with `next_offset` when present. Export the returned page as JSON, or quote CSV cells and neutralize formula-prefixed text before exporting. Academic statements without ORDER BY retain the engine's natural result order. The subquery UPDATE belongs on a separate rollback-only demonstration screen and returns a preview with `rolled_back: true`.

## UI states

Keep labels accessible and maintain focus after dialogs. Use a skeleton for the initial load and retain the last successful page during same-filter refreshes. Use a clear empty state for valid zero-row results. A 401 prompts sign-in, 403 hides inaccessible actions and explains the denied attempt, 404 redirects or shows resource unavailable, 409 asks the user to reload or correct a state conflict, 422 highlights fields, and 503 offers retry. Display `error.requestId` for support. Review confirmation dialogs for finance and irreversible lifecycle actions. Do not automatically replay writes after connection timeouts.
