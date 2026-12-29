# Entity guide

AI-generated study reference for the supplied ArenaX v2 specification, sections 6–8. Use [the interactive ERD](ERD.html) to inspect a rectangle and its attributes. The course requires independent work for assessment.

In the attribute column, ~ denotes a derived value and + denotes a set of values. The weak identifiers below are combined with the owner key. A Player uses the associated User identity under the name player_id.

| Entity | Identity | Other attributes | Reason for a separate identity or profile |
|---|---|---|---|
| User | user_id | email, display_name, status, created_at, password_hash | A login survives changes of role. Email is unique after case normalization. |
| Role | role_id | role_name | A permission bundle can be shared by many accounts. |
| Player | player_id | gamer_tag, birth_date, ~age, +languages | A player inherits the account identity. Age is computed on the relevant eligibility date. Languages are optional for team communication. |
| Organiser | user_id | organization_name | The account responsible for its own events and fee confirmations. |
| Referee | user_id | certification | An official can have many assignments, subject to conflict checks. |
| Ban | ban_id | starts_at, ends_at, reason | A dated restriction can expire without removing history. |
| AuditEvent | event_id | action, entity_type, entity_id, occurred_at, correlation_id | A record of a sensitive action by an account. Exclude passwords and evidence content. |
| Team | team_id | name, status, created_at | A team retains its identity through changes of captain and roster. |
| Invitation | invitation_id | sent_at, status, responded_at | A pending invitation grants no playing rights. |
| RosterMembership | membership_id | role, joined_at, left_at | One accepted spell on one team. A later rejoin creates a fresh spell. An active team needs exactly one captain. |
| Competitor | competitor_id | entry_kind | A shared identity for one player or one team. Participation in the category is optional for both source sets. |
| GameTitle | title_id | name, publisher | A title may be listed before its first event. |
| Venue | venue_id | name, city, capacity | One physical site can host several LAN events. |
| Tournament | tournament_id | name, format, entry_type, capacity, roster_size, entry_fee, deadline, start_at, status, ~confirmed_count | Exactly one organiser, title and modality. Capacity counts confirmed entries. |
| OnlineTournament | tournament_id | platform | Inherits event details and requires a platform. |
| LANTournament | tournament_id | ticket_capacity | Inherits event details and uses a physical venue. |
| Registration | registration_id | fee_snapshot, status, registered_at, confirmed_at | One application per competitor and tournament. The snapshot preserves the quoted fee. |
| Stage | stage_id | name, stage_order, format | An ordered competition phase inside one event. |
| Match | match_id | round_no, scheduled_at, best_of, status | A scheduled contest belongs to a stage even before both participants are known. |
| Game | match_id, game_no | status | A game number is local to its match. Its full key is (match_id, game_no). Versioned scores belong to result history. |
| MatchResult | result_id | revision_no, reason, submitted_at, verified_at, ~dispute_deadline | One immutable submission per revision. The verified revision opens a 30-minute filing window. |
| Dispute | dispute_id | reason, status, created_at | An affected captain or solo player can challenge a verified revision before its deadline. |
| Decision | decision_id | outcome, notes, decided_at | An independent review records uphold, correct or replay. Preserve previous versions. |
| SyncRequest | correlation_id | operation, status, created_at | A retryable evidence request has one stable ID. Zarak owns the private MongoDB evidence service. |
| Payment | payment_id | amount, method, reference, recorded_at | A paid confirmation records one successful receipt. A free entry has none. |
| Refund | refund_id | amount, reason, reference, recorded_at | Several partial refunds may reference one receipt. Their total cannot exceed that receipt. |
| PrizeAllocation | tournament_id, placement | amount | A configured award for a place within an event. Full key (tournament_id, placement). |
| Payout | payout_id | amount, reference, status, recorded_at | At most one payout record per allocation. Check official placement and unresolved disputes before recording. |
| Sponsor | sponsor_id | name | Optional organization with access limited to its own agreements. |
| Sponsorship | sponsorship_id | amount, agreed_at, status | An optional agreement supports a specific entry in a specific event. |
| Ticket | ticket_id | price, status, reference | Optional admission to a LAN event. Capacity is independent of competitor slots. |

## Assumptions for discussion

- Display name has two components in the illustration. Decide whether two parts are needed before storing them separately. Language is an optional set for communication.
- The payment example models successful receipts only. Storing failed attempts would change the number of related rows.
- The diagrams assume one award per registration and one decision per case. A tournament with shared placements, multiple prizes or appeals needs a different rule.
- Game identifies the contest within the series. Scores depend on the game and result revision together. The same game may therefore have a different recorded score in a corrected revision.
- The conceptual model uses relationship attributes for assignments, roles, occupied match slots, snapshots, incidents and score history. These require attention during mapping. The diagrams omit physical storage details and MongoDB collection definitions.
