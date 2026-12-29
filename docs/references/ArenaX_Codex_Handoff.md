# ArenaX EERD and implementation handoff

Use this file and **ArenaX_Chen_EERD_Final.html** alongside the existing project proposal and specification. The final EERD adds **Stage**, **Match Result**, and **Prize Payout** to the compact conceptual diagram. All three already appear in the ArenaX specification. Inspect the repository to determine which migrations, APIs, screens, and tests already exist. Extend the existing implementation where a gap remains.

## Entity details

| Entity | Identifier | Main attributes and responsibilities |
|---|---|---|
| User | user_id | Display name, email, account status. Holds one or more application roles through the existing role assignment model. |
| Player | user_id inherited from User | Gamer tag, birth date. Can join teams and compete solo. |
| Organiser | user_id inherited from User | Organisation name. Owns and operates tournaments. |
| Referee | user_id inherited from User | Certification. Can submit or verify results within permitted assignments. |
| Team | team_id | Name and status. Membership tracks player, team, role, joined_at and left_at. |
| Competitor | competitor_id | Exactly one player or team reference. A given player or team maps to at most one competitor. |
| Tournament | tournament_id | Name, format, fixed SOLO or TEAM entry type, fee, capacity, deadline, modality and status. |
| Online Event | tournament_id inherited from Tournament | Platform. |
| LAN Event | tournament_id inherited from Tournament | Venue reference and ticket capacity. |
| Registration | registration_id | Tournament, competitor, fee_snapshot, status and registered_at. Unique per tournament and competitor. |
| Payment | payment_id | Registration, amount, method, unique reference, status and recorded_at. |
| **Stage** | stage_id | Tournament, name, stage_order and format. Each round in the bracket belongs to a match within its stage. One single-elimination stage is enough for the MVP. |
| Match | match_id | Stage, round_no, scheduled time, best_of, status, dispute_deadline and optional final_result_id. |
| Game | match_id + game_no | game_no is the partial key. Store the individual game scores. Preserve historical score evidence when a result is corrected. |
| **Match Result** | result_id | Match, revision_no, winner_registration_id, submitted_by, verified_by, reason and created_at. Enforce UNIQUE(match_id, revision_no). |
| Dispute | dispute_id | Match, disputed result revision, raised_by, reason, status and created_at. |
| **Prize Payout** | payout_id | Tournament, placement, registration, amount, reference and status. Unique reference and one payout per tournament and placement. |

## Relationships and rules

Each cardinality describes how many relationship instances one record at that end can participate in.

| Relationship | Cardinalities and constraints |
|---|---|
| User specializes into Player, Organiser and Referee | Partial and overlapping. A user may have none or several of these profiles. Subtype rows share the user key. |
| Player belongs to Team | Player 0..N, Team 1..N in the conceptual model. Retain membership history. If the existing app permits an empty draft team, enforce active membership and captain rules at the applicable lifecycle transition. |
| Player or Team forms Competitor | Every competitor represents exactly one player or one team. Enforce the exclusive choice and unique references. |
| Organiser creates Tournament | Organiser 0..N, Tournament exactly 1. Enforce ownership when changing a tournament. |
| Tournament specializes into Online Event or LAN Event | Total and disjoint. Require the modality-specific fields and one matching subtype. |
| Competitor registers for Tournament | 0..N at each end. The associative Registration represents one competitor in one tournament. Only confirmed registrations consume capacity. Lock the eligible roster snapshot for team play. |
| Registration records Payment | Registration 0..N, Payment exactly 1 registration. A free registration can have no payment record. Keep existing transaction and retry protections. |
| Tournament has Stage | Tournament 0..N, Stage exactly 1 tournament. A draft may lack stages. Use stage_order for deterministic listing and preserve the existing format rules. |
| Stage schedules Match | Stage 0..N, Match exactly 1 stage. Pick the stage from the match record when deriving its tournament. |
| Registration plays in Match | Registration 0..N, Match 0..2 for the MVP bracket. Use match slots with nullable registration until filled. Reject entries belonging to a different event. |
| Referee officiates Match | 0..N at both ends through assignments. Restrict result operations to authorized referees and check conflicts. |
| Match contains Game | Match 0..N, Game exactly 1 match. Game has total participation in this identifying relationship. |
| Match has Match Result | Match 0..N, Result exactly 1 match. Each revision preserves its winner and audit history. final_result_id selects at most one official result and must refer to a revision of that match. |
| Match has Dispute | Match 0..N, Dispute exactly 1 match. The referenced result revision must belong to the same match. |
| Registration awarded Prize Payout | Registration 0..N, Payout exactly 1 registration. Each payout must reference an existing Prize Allocation using the composite pair (tournament_id, placement). The recipient registration must belong to the same tournament and have that official placement. |

Result winners, prize allocations, score histories, and audit responsibilities are spelled out here to keep the diagram readable. The diagram covers the tournament lifecycle. Use the full project specification for the remaining modules.

## Codex implementation instructions

1. **Inspect current work.** Read the actual project instructions, schema and migrations, services, API routes, screens and tests. For STAGES, MATCH_RESULTS and PRIZE_PAYOUTS, identify what already works, what is missing, and which existing constraints enforce the rules above. Preserve established names, IDs, status values and API shapes where they already meet the requirement.
2. **Connect stages to brackets.** Reuse existing stage creation and bracket seeding. For a single-elimination event, create or choose its stage and assign seeded matches to it in the same transaction. The tournament detail should group matches by stage and then round. Avoid adding a league scheduler solely for this EERD.
3. **Complete result revisions and finalization.** Check the assigned referee, series outcome and competing registrations. Append revisions on correction and keep earlier records. On verification, enforce the specified dispute window. On finalization, lock the match, validate the same-match result reference and check unresolved disputes. Set the official result and advance the winner together. A retry must not advance the same winner twice.
4. **Complete prize payout recording.** Use the configured allocation as the source for placement and amount. Accept a payout only when the official placement is established, required disputes are resolved, and the recipient matches the placement. Store the receipt reference and audit event through the existing transaction path. Enforce allocation uniqueness at the database level and handle duplicate requests consistently. Record payouts only. The project models the record of a payout.
5. **Update the current UI and docs.** Show stage headings in the bracket, result revision history with the official result in match details, and allocation eligibility plus payout status in Finance. Reuse the existing Oracle data and role checks. Check empty, unavailable and forbidden states. Update diagrams or the data dictionary if verified implementation names differ.
6. **Verify end to end.** Seed an event, confirm entries, seed its stage and matches, submit and verify a result, resolve a dispute or close its window, finalize, and record the eligible payout. Check an early finalize, a result from another match, a wrong-event registration, a wrong placement, and a duplicate payout. Verify rollback on a failing transaction and verify repeated finalization. Report files changed, what was already present, checks run, and any unverified Oracle behavior. Apply migrations only in the appropriate development environment.

## Owner split

- **Ashar** owns Oracle constraints and migrations plus stage seeding, result revision and payout transaction logic.
- **Zarak** owns display and reporting integration for stages, result history and payouts using Ashar’s APIs.
- **Both** verify the same seeded tournament from registration through payout.
