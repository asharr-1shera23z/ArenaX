# Relationship guide

AI-generated study reference. Refer to [the ERD](ERD.html) for the exact diagram and [the EERD](EERD.html) for subtype constraints. Each row describes a connection on one sheet. Repeated boxes refer to the same entity across sheets.

Read the pair next to an entity as the number of associations one instance can have. A minimum of zero is partial participation. A minimum of one is total participation. For example, each registration enters exactly one tournament and a tournament may have any number of registrations, including zero.

## System overview

### Competition lifecycle

Read each (min,max) at the entity beside it. A competitor represents exactly one source, Player XOR Team. Select a rectangle to inspect its attributes.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Player (0,1) | Maps to | Competitor (0,1) | 1:1 | — |
| Competitor (0,N) | Applies via | Registration (1,1) | 1:N | — |
| Player (0,N) | Holds | RosterMembership (1,1) | 1:N | — |
| RosterMembership (1,1) | Belongs to | Team (0,N) | N:1 | — |
| Competitor (0,1) | Maps to | Team (0,1) | 1:1 | — |
| Registration (1,1) | Enters | Tournament (0,N) | N:1 | — |
| Tournament (0,N) | Contains | Stage (1,1) | 1:N | — |
| Stage (0,N) | Schedules | Match (1,1) | 1:N | — |
| Match (0,N) | Identifies | Game (1,1) | 1:N | identifying |

### From application to settlement

A challenged result holds advancement. Payment history survives withdrawal. A prize requires an official placement.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Payment (1,1) | Pays for | Registration (0,1) | 1:1 | — |
| Registration (1,1) | Enters | Tournament (0,N) | N:1 | — |
| Payment (0,N) | Has refund | Refund (1,1) | 1:N | — |
| Registration (0,1) | Receives | Payout (1,1) | 1:1 | — |
| Tournament (0,N) | Defines | PrizeAllocation (1,1) | 1:N | identifying |
| PrizeAllocation (0,1) | Funds | Payout (1,1) | 1:1 | — |
| Dispute (1,1) | Challenges | MatchResult (0,N) | N:1 | — |
| MatchResult (1,1) | Revises | Match (0,N) | N:1 | — |

## Users & authorization

### Identity and access

Roles carry permissions. A ban applies to one player for a time interval. A user may perform many audited actions.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Role (0,N) | Granted to | User (0,N) | M:N | granted_at |
| User (0,N) | Performs | AuditEvent (1,1) | 1:N | — |
| User (0,1) | Has profile | Player (1,1) | 1:1 | — |
| Player (0,N) | Receives | Ban (1,1) | 1:N | — |

### Profile ownership

An account can hold more than one profile. The EER diagram makes the overlap explicit.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| User (0,1) | Plays as | Player (1,1) | 1:1 | — |
| User (0,1) | Organises as | Organiser (1,1) | 1:1 | — |
| User (0,1) | Officiates as | Referee (1,1) | 1:1 | — |
| Player (0,N) | Receives | Ban (1,1) | 1:N | — |
| Organiser (0,N) | Owns | Tournament (1,1) | 1:N | — |

## Teams & players

### Roster history

Membership resolves the player–team M:N relationship. Role and dates belong to each membership period. A team can be empty while being set up.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Player (0,N) | Holds | RosterMembership (1,1) | 1:N | — |
| RosterMembership (1,1) | Belongs to | Team (0,N) | N:1 | — |
| Player (0,N) | Receives | Ban (1,1) | 1:N | — |
| User (0,N) | Creates | Team (1,1) | 1:N | — |
| Invitation (1,1) | Sent by | User (0,N) | N:1 | — |

### Invitations and confirmed lineups

Player is repeated for clarity. A pending application has no snapshot. A confirmed one needs exactly the eligible roster size and a player can appear only once per event.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Team (0,N) | Issues | Invitation (1,1) | 1:N | — |
| Invitation (1,1) | Invites | Player (0,N) | N:1 | — |
| Team (0,1) | Maps to | Competitor (0,1) | 1:1 | — |
| Competitor (0,N) | Applies via | Registration (1,1) | 1:N | — |
| Registration (0,N) | Snapshots | Player (0,N) | M:N | frozen_at |

## Tournament & registration

### Event setup

Every tournament is either online or LAN. Use the enhanced view for total, disjoint specialization.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Organiser (0,N) | Owns | Tournament (1,1) | 1:N | — |
| Tournament (1,1) | Uses title | GameTitle (0,N) | N:1 | — |
| Tournament (0,1) | Held on LAN | LANTournament (1,1) | 1:1 | — |
| LANTournament (1,1) | Hosted at | Venue (0,N) | N:1 | — |

### Application and eligibility

A single entry joins one competitor to one tournament. Reject mismatched entry type, expired applications, bans and duplicate players. Recheck capacity under lock.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Player (0,1) | Maps to | Competitor (0,1) | 1:1 | — |
| Team (0,1) | Maps to | Competitor (0,1) | 1:1 | — |
| Competitor (0,N) | Applies via | Registration (1,1) | 1:N | — |
| Registration (1,1) | Enters | Tournament (0,N) | N:1 | — |
| Player (0,N) | Appears in | Registration (0,N) | M:N | frozen_at |
| Player (0,N) | Receives | Ban (1,1) | 1:N | — |
| Registration (0,1) | Has receipt | Payment (1,1) | 1:1 | — |
| Tournament (0,1) | Held online | OnlineTournament (1,1) | 1:1 | — |

## Matches & competition

### Competition structure

Game is weak. A score pair belongs to one game and one result revision of the same match. A forfeit requires a reason and may have no game scores.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Tournament (0,N) | Contains | Stage (1,1) | 1:N | — |
| Stage (0,N) | Schedules | Match (1,1) | 1:N | — |
| Tournament (0,N) | Accepts | Registration (1,1) | 1:N | — |
| Match (0,N) | Identifies | Game (1,1) | 1:N | identifying |
| Registration (0,N) | Wins | MatchResult (1,1) | 1:N | — |
| MatchResult (0,N) | Scores | Game (0,N) | M:N | score_a · score_b |

### Slots, officials and progression

The two Match boxes are roles of one entity. Each source feeds at most one later match. A target has at most two sources. Enforce distinct slots and an acyclic bracket.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Registration (0,N) | Contests | Match (0,2) | 2:N | slot_no · check_in |
| Match (0,N) | Assigned to | Referee (0,N) | M:N | assigned_at |
| Match (0,1) | Feeds | Match (0,2) | 2:1 | target_slot, source → target |

### Incident report

One report identifies the reporting referee, the match and the affected player together. Validate the assignment and the confirmed lineup. Repeated incidents need distinct incident numbers.

Referee (0,N), Match (0,N) and Player (0,N) participate in Reports. Each occurrence requires one instance of all three. The relationship records incident_no, type, recorded_at and notes.

## Disputes & verification

### Result revisions

Each dispute points to the exact submitted revision. The review assignment may be empty before triage. Exclude involved players and the original official from review.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Registration (0,N) | Wins | MatchResult (1,1) | 1:N | — |
| MatchResult (1,1) | Revises | Match (0,N) | N:1 | — |
| MatchResult (0,N) | Challenged by | Dispute (1,1) | 1:N | — |
| User (0,N) | Files | Dispute (1,1) | 1:N | — |
| Dispute (0,1) | Assigned to | Referee (0,N) | N:1 | — |
| Match (0,N) | Staffed by | Referee (0,N) | M:N | assigned_at |

### Review and decision

Only a revision of that match can become final. A correction or replay needs fresh verification. An uphold retains the original deadline. Evidence sync may require retries.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Match (0,1) | Adopts final | MatchResult (0,1) | 1:1 | — |
| MatchResult (0,1) | Verified by | Referee (0,N) | N:1 | verified_at |
| MatchResult (0,N) | Challenged by | Dispute (1,1) | 1:N | — |
| SyncRequest (1,1) | Evidence for | Dispute (0,N) | N:1 | — |
| Dispute (0,1) | Closed by | Decision (1,1) | 1:1 | — |
| Referee (0,N) | Decides | Decision (1,1) | 1:N | — |

### Submission and responsibility

A submitted result names a participating registration. The official must be assigned to this match and independent of its competitors.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Match (0,N) | Has revision | MatchResult (1,1) | 1:N | — |
| MatchResult (1,1) | Submitted by | Referee (0,N) | N:1 | submitted_at |
| Match (1,1) | Part of | Stage (0,N) | N:1 | — |
| MatchResult (1,1) | Names winner | Registration (0,N) | N:1 | — |
| Dispute (0,1) | Reviewed by | Referee (0,N) | N:1 | — |

## Finance & payouts

### Receipts and prize eligibility

One prize per recipient per event is assumed. A payout must match both the official placement and the configured amount. Keep gross receipts, refunds and payouts distinct.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Payment (1,1) | Pays for | Registration (0,1) | 1:1 | — |
| Registration (1,1) | Enters | Tournament (0,N) | N:1 | — |
| Payment (0,N) | Has refund | Refund (1,1) | 1:N | — |
| Registration (0,1) | Receives | Payout (1,1) | 1:1 | — |
| Tournament (0,N) | Defines | PrizeAllocation (1,1) | 1:N | identifying |
| PrizeAllocation (0,1) | Funds | Payout (1,1) | 1:1 | — |

### Sponsorship and LAN tickets

Extension scope. An organization can authorize multiple users. Confirm ticket availability independently of competition slots.

| First end | Relationship | Second end | Ratio | Attributes or role |
|---|---|---|---|---|
| Sponsor (0,N) | Signs | Sponsorship (1,1) | 1:N | — |
| Sponsorship (1,1) | Backs | Registration (0,N) | N:1 | — |
| User (0,N) | Represents | Sponsor (0,N) | M:N | — |
| User (0,N) | Buys | Ticket (1,1) | 1:N | — |
| Ticket (1,1) | Admits to | LANTournament (0,N) | N:1 | — |

The ratio column gives maximum multiplicities in first-to-second order. For Contests, 2:N means up to two entries per match and many matches per entry. For Feeds, 2:1 means up to two predecessor matches per target and one target per source.
