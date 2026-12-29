# Entity decisions · 1.0

| Relation | Purpose and identity boundary | PK | Class |
|---|---|---|---|
| users | Login identity independent of profiles | user_id | Master |
| roles | Permission vocabulary reused across accounts | role_id | Fixed |
| user_roles | Grants many roles per account | user_id,role_id | Bridge |
| players | Competitive identity with optional birth date | player_id | Master |
| organisers | Ownership profile for multiple events | user_id | Master |
| referees | Certified match official | user_id | Master |
| teams | Reusable squad with an independent lifecycle | team_id | Master |
| roster_memberships | Historical tenure, including rejoining | membership_id | Transaction / detail |
| player_bans | Time-bounded eligibility exception | ban_id | Transaction / detail |
| competitors | Stable solo or team entrant identity | competitor_id | Master |
| game_titles | Reusable discipline shared by events | title_id | Master |
| venues | Physical site with its own capacity | venue_id | Master |
| tournaments | Configured competition and entry policy | tournament_id | Master |
| registrations | Application, confirmation and official finish | registration_id | Transaction / detail |
| registered_roster | Immutable lineup for one confirmed entry | registration_id,player_id | Transaction / detail |
| payments | Individual receipt or pending attempt | payment_id | Transaction / detail |
| stages | Ordered phase grouping rounds | stage_id | Transaction / detail |
| matches | Scheduled series and selected result | match_id | Transaction / detail |
| match_participants | Numbered slot reserved before advancement | match_id,slot_no | Transaction / detail |
| bracket_links | Winner routing between rounds | source_match_id | Transaction / detail |
| referee_assignments | Many officials per series with assignment time | match_id,referee_id | Transaction / detail |
| match_games | Dependent game with a local ordinal | match_id,game_no | Transaction / detail |
| match_results | Append-only verdict with two assigned officials | result_id | Transaction / detail |
| game_history | Historical game evidence for one verdict | result_id,game_no | Transaction / detail |
| disputes | Appeal against a specific revision | dispute_id | Transaction / detail |
| dispute_decisions | Single terminal review per appeal | decision_id | Transaction / detail |
| incident_reports | Occurrence linking official, match and player | incident_id | Transaction / detail |
| sponsors | Funding organisation independent of users | sponsor_id | Master |
| sponsor_users | Delegated sponsor access | sponsor_id,user_id | Bridge |
| sponsorships | Funding of one event entry | sponsorship_id | Transaction / detail |
| refunds | Separately dated reversal of a payment | refund_id | Transaction / detail |
| tickets | Individually referenced LAN admission | ticket_id | Transaction / detail |
| prize_allocations | Configured award for a place | tournament_id,placement | Transaction / detail |
| prize_payouts | Recorded transfer against an award | payout_id | Transaction / detail |
| audit_events | Actor and correlation trail across workflows | event_id | Transaction / detail |
