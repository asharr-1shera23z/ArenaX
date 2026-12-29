SELECT 'roles' relation_name, COUNT(*) actual_rows, 5 seed_rows FROM roles
UNION ALL
SELECT 'users' relation_name, COUNT(*) actual_rows, 150 seed_rows FROM users
UNION ALL
SELECT 'user_roles' relation_name, COUNT(*) actual_rows, 151 seed_rows FROM user_roles
UNION ALL
SELECT 'players' relation_name, COUNT(*) actual_rows, 105 seed_rows FROM players
UNION ALL
SELECT 'competitors' relation_name, COUNT(*) actual_rows, 125 seed_rows FROM competitors
UNION ALL
SELECT 'organisers' relation_name, COUNT(*) actual_rows, 15 seed_rows FROM organisers
UNION ALL
SELECT 'referees' relation_name, COUNT(*) actual_rows, 15 seed_rows FROM referees
UNION ALL
SELECT 'sponsors' relation_name, COUNT(*) actual_rows, 15 seed_rows FROM sponsors
UNION ALL
SELECT 'sponsor_users' relation_name, COUNT(*) actual_rows, 15 seed_rows FROM sponsor_users
UNION ALL
SELECT 'teams' relation_name, COUNT(*) actual_rows, 20 seed_rows FROM teams
UNION ALL
SELECT 'roster_memberships' relation_name, COUNT(*) actual_rows, 100 seed_rows FROM roster_memberships
UNION ALL
SELECT 'venues' relation_name, COUNT(*) actual_rows, 15 seed_rows FROM venues
UNION ALL
SELECT 'game_titles' relation_name, COUNT(*) actual_rows, 15 seed_rows FROM game_titles
UNION ALL
SELECT 'player_bans' relation_name, COUNT(*) actual_rows, 50 seed_rows FROM player_bans
UNION ALL
SELECT 'tournaments' relation_name, COUNT(*) actual_rows, 56 seed_rows FROM tournaments
UNION ALL
SELECT 'prize_allocations' relation_name, COUNT(*) actual_rows, 55 seed_rows FROM prize_allocations
UNION ALL
SELECT 'stages' relation_name, COUNT(*) actual_rows, 55 seed_rows FROM stages
UNION ALL
SELECT 'registrations' relation_name, COUNT(*) actual_rows, 229 seed_rows FROM registrations
UNION ALL
SELECT 'registered_roster' relation_name, COUNT(*) actual_rows, 688 seed_rows FROM registered_roster
UNION ALL
SELECT 'payments' relation_name, COUNT(*) actual_rows, 221 seed_rows FROM payments
UNION ALL
SELECT 'refunds' relation_name, COUNT(*) actual_rows, 54 seed_rows FROM refunds
UNION ALL
SELECT 'sponsorships' relation_name, COUNT(*) actual_rows, 54 seed_rows FROM sponsorships
UNION ALL
SELECT 'tickets' relation_name, COUNT(*) actual_rows, 116 seed_rows FROM tickets
UNION ALL
SELECT 'matches' relation_name, COUNT(*) actual_rows, 172 seed_rows FROM matches
UNION ALL
SELECT 'match_participants' relation_name, COUNT(*) actual_rows, 344 seed_rows FROM match_participants
UNION ALL
SELECT 'referee_assignments' relation_name, COUNT(*) actual_rows, 344 seed_rows FROM referee_assignments
UNION ALL
SELECT 'match_games' relation_name, COUNT(*) actual_rows, 171 seed_rows FROM match_games
UNION ALL
SELECT 'match_results' relation_name, COUNT(*) actual_rows, 171 seed_rows FROM match_results
UNION ALL
SELECT 'game_history' relation_name, COUNT(*) actual_rows, 171 seed_rows FROM game_history
UNION ALL
SELECT 'incident_reports' relation_name, COUNT(*) actual_rows, 55 seed_rows FROM incident_reports
UNION ALL
SELECT 'disputes' relation_name, COUNT(*) actual_rows, 55 seed_rows FROM disputes
UNION ALL
SELECT 'dispute_decisions' relation_name, COUNT(*) actual_rows, 55 seed_rows FROM dispute_decisions
UNION ALL
SELECT 'audit_events' relation_name, COUNT(*) actual_rows, 170 seed_rows FROM audit_events
UNION ALL
SELECT 'bracket_links' relation_name, COUNT(*) actual_rows, 112 seed_rows FROM bracket_links
UNION ALL
SELECT 'prize_payouts' relation_name, COUNT(*) actual_rows, 50 seed_rows FROM prize_payouts;
