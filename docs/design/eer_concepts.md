# Reading the enhanced model

AI-generated study notes for [EERD.html](EERD.html). Use the headings below to select a module, then choose its first diagram. The conventions follow the supplied proposal, section 7.

## System overview · Inheritance and entry identity

Read down for specialization and up for generalization. Shared attributes move to the parent. Player and Team contribute different identities to the competitor category.

## Users & authorization · Overlapping user profiles

A single line allows an account with no specialist profile. The o circle allows several profiles at once. Each subtype inherits user_id, email and account status.

## Teams & players · Competitor as a union category

Only some players and teams register to compete. One Competitor comes from exactly one source. Unique source references plus an exclusive-or rule prevent ambiguous identities.

## Tournament & registration · Disjoint event types

The double line requires every event to choose a subtype. The d circle excludes dual membership. Both inherit tournament_id, dates, capacity and fee.

## Matches & competition · Match and game composition

The filled diamond marks the whole. A game cannot exist outside its owning match. In Chen notation the same dependency uses a weak entity and an identifying relationship.

## Disputes & verification · Verification and review

A reviewer is a Referee and inherits the corresponding user identity. A separate assignment to a dispute permits independent review.

## Finance & payouts · Sponsoring an entry

The dashed boundary treats one competitor entering one tournament as a unit. Sponsorship targets that registration, so the same team can have different backing at different events.

## Check your reasoning

- If an administrator has no playing or officiating profile, would the diagram permit the account? Which line tells you?
- A captain can also be a referee. Which restriction would stop them from reviewing their own disputed match? Inheritance alone does not check assignment or independence.
- Could Game 1 exist in two different matches? Compare a partial key with the full key, then explain why a repeated incident needs a separate occurrence identifier.
- Why can two teams with the same sponsor compete in different events without sharing an agreement? Trace the aggregated registration.
- Compare the role of Match as both source and destination in Feeds with the three distinct participants in Reports. Explain what information would disappear if the incident were split into unrelated pairs.
