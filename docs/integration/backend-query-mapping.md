# Query Center mapping

All rows below map to the Admin Query Center. The Screen column identifies the product context for demonstrating each query. Regular user screens use the separate scoped APIs.

| ID | Title | Store | Concept | Screen | Parameters |
| --- | --- | --- | --- | --- | --- |
| Q01 | Published open tournaments | Oracle | SELECT WHERE | discover | None |
| Q02 | Events by game and modality | Oracle | AND | discover | `mode_name`, `title` |
| Q03 | Search team names | Oracle | LIKE | teams | `term` |
| Q04 | Upcoming matches by date range | Oracle | BETWEEN | schedule | `from_time`, `to_time` |
| Q05 | Confirmed entries sorted by date | Oracle | ORDER BY | registration | `event_id` |
| Q06 | Pending fee records | Oracle | WHERE | finance | None |
| Q07 | Players without optional profile data | Oracle | IS NULL | admin | None |
| Q08 | Distinct supported tournament formats | Oracle | DISTINCT | filter | None |
| Q09 | Uppercase gamer tags and name lengths | Oracle | UPPER LENGTH | players | None |
| Q10 | Days until entry deadline | Oracle | Date functions | discover | None |
| Q11 | Format registration timestamps | Oracle | TO_CHAR | receipts | `event_id` |
| Q12 | Display missing optional fields | Oracle | NVL | reports | None |
| Q13 | Team roster with player names | Oracle | INNER JOIN | teams | `team_id` |
| Q14 | Tournament entries with competitor names | Oracle | multi-join | registration | `event_id` |
| Q15 | Teams including those with no registrations | Oracle | LEFT JOIN | teams | None |
| Q16 | Referees including those without assignments | Oracle | LEFT JOIN | referee | None |
| Q17 | Match participants and game scores | Oracle | multi-join | matches | `match_id` |
| Q18 | Previous and next bracket match | Oracle | self-join | bracket | `stage_id` |
| Q19 | Teams with prior head-to-head match | Oracle | self-join | history | None |
| Q20 | Payments and associated refunds | Oracle | LEFT JOIN | ledger | None |
| Q21 | Disputes with referee decision history | Oracle | multi-join | disputes | None |
| Q22 | Sponsor entries and event placements | Oracle | multi-join | sponsor | `sponsor_id` |
| Q23 | Events above average confirmed participation | Oracle | subquery | analytics | None |
| Q24 | Teams with no finalized losses in selected event | Oracle | NOT EXISTS | analytics | `event_id` |
| Q25 | Players with no registrations | Oracle | NOT EXISTS | admin | None |
| Q26 | Events whose fee exceeds average fee | Oracle | scalar subquery | analytics | None |
| Q27 | Competitors with all required league fixtures finalized | Oracle | double NOT EXISTS | league | `league_id` |
| Q28 | Players in every selected required event | Oracle | division equivalent | analytics | `first_id`, `second_id` |
| Q29 | Completed tournaments with outstanding payout | Oracle | EXISTS | finance | None |
| Q30 | Matches awaiting finalization with no open disputes | Oracle | correlated subquery | referee | None |
| Q31 | Confirmed entry count by tournament | Oracle | COUNT GROUP BY | dashboard | None |
| Q32 | Gross confirmed fee receipts by event | Oracle | SUM | finance | None |
| Q33 | Events with more than N entries | Oracle | HAVING | analytics | `minimum` |
| Q34 | Average fee by game title | Oracle | AVG | analytics | None |
| Q35 | Maximum and minimum event prize allocation | Oracle | MAX MIN | finance | None |
| Q36 | Finalized wins per competitor | Oracle | GROUP BY | leaderboard | None |
| Q37 | Referee completed match and dispute workload | Oracle | aggregation | referee | None |
| Q38 | Monthly net receipts after refunds | Oracle | grouping | finance | None |
| Q39 | Competitors entered in either of two events | Oracle | UNION | analytics | `first_id`, `second_id` |
| Q40 | Competitors entered in both selected events | Oracle | INTERSECT | analytics | `first_id`, `second_id` |
| Q41 | Registered competitors minus confirmed competitors | Oracle | MINUS | registration | `open_id` |
| Q42 | Combine fee and ticket ledger rows | Oracle | UNION ALL | finance | None |
| Q43 | Public finalized match results | Oracle | V_PUBLIC_RESULTS | public | None |
| Q44 | Confirmed entries and roster summary | Oracle | V_CONFIRMED_ENTRIES | organiser | `event_id` |
| Q45 | Event revenue breakdown | Oracle | V_TOURNAMENT_REVENUE | finance | None |
| Q46 | Referee workload report | Oracle | V_REFEREE_WORKLOAD | admin | None |
| Q47 | Team participation history | Oracle | V_TEAM_HISTORY | teams | `team_id` |
| Q48 | Pending eligible payouts | Oracle | V_PENDING_PAYOUTS | finance | None |
| Q49 | Telemetry by match and game | MongoDB | Mongo find | match detail | `game`, `match` |
| Q50 | Stats of selected player | MongoDB | Mongo array filter/projection | player | `limit`, `player` |
| Q51 | Games by title and map | MongoDB | Mongo find | analytics | `limit`, `map`, `title` |
| Q52 | Evidence for assigned dispute | MongoDB | Mongo find | disputes | `dispute` |
| Q53 | Player activity by date range | MongoDB | Mongo range/sort | admin | `from`, `limit`, `player`, `until` |
| Q54 | Recent telemetry records by source | MongoDB | Mongo sort/limit | admin | `limit`, `source` |
| Q55 | Total kills per Valorant player | MongoDB | unwind/group/sort | stats | None |
| Q56 | Kill/death ratio (zero deaths handled) | MongoDB | aggregation/project | stats | None |
| Q57 | Average assists per player per game | MongoDB | aggregation | stats | None |
| Q58 | Most played maps by title | MongoDB | group/count | analytics | None |
| Q59 | Tekken rounds won by player/character | MongoDB | match/unwind/group | stats | None |
| Q60 | Evidence counts by type and dispute | MongoDB | group | dispute analytics | None |
