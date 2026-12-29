# Relationship catalog · 1.0

Read the pair at the named end as its number of links. Each child has at most one parent per FK. Nullability permits an unfilled role. Parents can exist before any child, with narrower lifecycle rules in the mapping.

| Child | Participation | Relationship and columns | Parent | Participation | Ratio |
|---|---|---|---|---|---|
| user_roles | 1,1 | has account (user_id) | users | 0,N | N:1 |
| user_roles | 1,1 | grants (role_id) | roles | 0,N | N:1 |
| players | 1,1 | inherits (player_id) | users | 0,1 | 1:1 |
| organisers | 1,1 | inherits (user_id) | users | 0,1 | 1:1 |
| referees | 1,1 | inherits (user_id) | users | 0,1 | 1:1 |
| teams | 1,1 | created by (created_by) | users | 0,N | N:1 |
| roster_memberships | 1,1 | joins team (team_id) | teams | 0,N | N:1 |
| roster_memberships | 1,1 | enlists (player_id) | players | 0,N | N:1 |
| player_bans | 1,1 | restricts (player_id) | players | 0,N | N:1 |
| competitors | 0,1 | represents (player_id) | players | 0,1 | 1:1 |
| competitors | 0,1 | represents (team_id) | teams | 0,1 | 1:1 |
| tournaments | 1,1 | owned by (organiser_id) | organisers | 0,N | N:1 |
| tournaments | 1,1 | plays title (title_id) | game_titles | 0,N | N:1 |
| tournaments | 0,1 | hosted at (venue_id) | venues | 0,N | N:1 |
| registrations | 1,1 | enters event (tournament_id) | tournaments | 0,N | N:1 |
| registrations | 1,1 | admits (competitor_id) | competitors | 0,N | N:1 |
| registered_roster | 1,1 | freezes player (player_id) | players | 0,N | N:1 |
| registered_roster | 1,1 | snapshots (registration_id,tournament_id) | registrations | 0,N | N:1 |
| payments | 1,1 | pays for (registration_id) | registrations | 0,N | N:1 |
| stages | 1,1 | divides (tournament_id) | tournaments | 0,N | N:1 |
| matches | 1,1 | scheduled in (stage_id) | stages | 0,N | N:1 |
| matches | 0,1 | selects final (match_id,final_result_id) | match_results | 0,1 | 1:1 |
| match_participants | 1,1 | fills match (match_id) | matches | 0,2 | N:1 |
| match_participants | 0,1 | seats (registration_id) | registrations | 0,N | N:1 |
| bracket_links | 1,1 | advances from (source_match_id) | matches | 0,1 | 1:1 |
| bracket_links | 1,1 | feeds slot (target_match_id,target_slot) | match_participants | 0,1 | 1:1 |
| referee_assignments | 1,1 | covers (match_id) | matches | 0,N | N:1 |
| referee_assignments | 1,1 | assigns (referee_id) | referees | 0,N | N:1 |
| match_games | 1,1 | identifies (match_id) | matches | 0,N | N:1 |
| match_results | 1,1 | revises (match_id) | matches | 0,N | N:1 |
| match_results | 1,1 | declares win (match_id,winner_registration_id) | match_participants | 0,N | N:1 |
| match_results | 1,1 | submitted by (match_id,submitted_by) | referee_assignments | 0,N | N:1 |
| match_results | 1,1 | verified by (match_id,verified_by) | referee_assignments | 0,N | N:1 |
| game_history | 1,1 | archives (result_id) | match_results | 0,N | N:1 |
| disputes | 1,1 | raised by (raised_by) | players | 0,N | N:1 |
| disputes | 1,1 | contests (match_id,result_id) | match_results | 0,N | N:1 |
| dispute_decisions | 1,1 | settles (dispute_id) | disputes | 0,1 | 1:1 |
| dispute_decisions | 1,1 | reviewed by (referee_id) | referees | 0,N | N:1 |
| incident_reports | 1,1 | involves (player_id) | players | 0,N | N:1 |
| incident_reports | 1,1 | reported by (match_id,referee_id) | referee_assignments | 0,N | N:1 |
| sponsor_users | 1,1 | authorizes (sponsor_id) | sponsors | 0,N | N:1 |
| sponsor_users | 1,1 | links login (user_id) | users | 0,N | N:1 |
| sponsorships | 1,1 | funded by (sponsor_id) | sponsors | 0,N | N:1 |
| sponsorships | 1,1 | backs entry (registration_id) | registrations | 0,N | N:1 |
| refunds | 1,1 | rebates (payment_id) | payments | 0,N | N:1 |
| tickets | 1,1 | admits to (tournament_id) | tournaments | 0,N | N:1 |
| tickets | 1,1 | bought by (buyer_id) | users | 0,N | N:1 |
| prize_allocations | 1,1 | budgets (tournament_id) | tournaments | 0,N | N:1 |
| prize_payouts | 1,1 | executes (tournament_id,placement,amount) | prize_allocations | 0,1 | 1:1 |
| prize_payouts | 1,1 | rewards (registration_id,tournament_id,placement) | registrations | 0,1 | 1:1 |
| audit_events | 1,1 | acted by (actor_id) | users | 0,N | N:1 |
