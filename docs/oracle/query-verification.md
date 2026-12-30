# Oracle query verification · Q01–Q48

Ashar ran each checked-in statement on the FreeSQL seed. Rows and elapsed seconds below are observed results with the runner’s example parameters. Each interpretation refers to the captured fixture. Elapsed time includes execute and fetch over the network. Row order is unspecified wherever the SQL has no ORDER BY. Q10 changes with the server clock.

The complete column headings and rows are in the private captures `evidence/ashar-q01-24.txt` and `evidence/ashar-q25-48.txt`. The consolidated private report `evidence/oracle-query-results.md` includes every row alongside the SQL concept and interpretation. See the [query catalog](../query_catalog.md) for SQL and expected semantics.

| Query | SQL concept | Sample binds | Rows | Seconds | Observed result and interpretation |
| --- | --- | --- | ---: | ---: | --- |
| [Q01](../../database/oracle/queries/Q01.sql) Published open tournaments | SELECT WHERE | None | 1 | 0.299 | 56 Sukkur Cup is the only event open beyond the capture time. |
| [Q02](../../database/oracle/queries/Q02.sql) Events by game and modality | AND | `title=Valorant, mode_name=LAN` | 28 | 0.566 | 28 Valorant LAN events are available to the filter, including Lahore Cup 1. |
| [Q03](../../database/oracle/queries/Q03.sql) Search team names | LIKE | `term=Falcons` | 1 | 0.285 | The term Falcons resolves to team 1, Lahore Falcons. |
| [Q04](../../database/oracle/queries/Q04.sql) Upcoming matches by date range | BETWEEN | `from_time=2024-01-01 00:00 +00:00, to_time=2030-01-01 00:00 +00:00` | 1 | 0.281 | Scheduled match 556 is the only scheduled match in the selected window. |
| [Q05](../../database/oracle/queries/Q05.sql) Confirmed entries sorted by date | ORDER BY | `event_id=1` | 4 | 0.554 | Event 1 has four confirmed entries in registration-time order. |
| [Q06](../../database/oracle/queries/Q06.sql) Pending fee records | WHERE | None | 1 | 0.280 | Payment 565 is pending for PKR 1,000. It is outside confirmed gross receipts. |
| [Q07](../../database/oracle/queries/Q07.sql) Players without optional profile data | IS NULL | None | 15 | 0.556 | 15 players have no recorded birth date. |
| [Q08](../../database/oracle/queries/Q08.sql) Distinct supported tournament formats | DISTINCT | None | 2 | 0.554 | The fixture contains SINGLE_ELIM and LEAGUE. |
| [Q09](../../database/oracle/queries/Q09.sql) Uppercase gamer tags and name lengths | UPPER LENGTH | None | 105 | 0.843 | 105 tags were uppercased and measured. ACES105 has seven characters. |
| [Q10](../../database/oracle/queries/Q10.sql) Days until entry deadline | Date functions | None | 1 | 0.280 | The one open event has 26,299.07 days left at capture time. This value moves with the clock. |
| [Q11](../../database/oracle/queries/Q11.sql) Format registration timestamps | TO_CHAR | `event_id=1` | 4 | 0.564 | Four event 1 registration timestamps were formatted with timezone offsets. Entry 11 was registered on 2024-01-14 UTC. |
| [Q12](../../database/oracle/queries/Q12.sql) Display missing optional fields | NVL | None | 105 | 0.831 | The report returned 105 display values, substituting a label when birth year is missing. |
| [Q13](../../database/oracle/queries/Q13.sql) Team roster with player names | INNER JOIN | `team_id=1` | 5 | 0.569 | Five active roster rows for team 1 include captain falcons1. |
| [Q14](../../database/oracle/queries/Q14.sql) Tournament entries with competitor names | multi-join | `event_id=1` | 4 | 0.567 | Four registrations belong to event 1. Entry 11 resolves to Lahore Falcons. |
| [Q15](../../database/oracle/queries/Q15.sql) Teams including those with no registrations | LEFT JOIN | None | 20 | 0.561 | All 20 teams were retained, including teams without registrations. Sialkot Ravens has six entries. |
| [Q16](../../database/oracle/queries/Q16.sql) Referees including those without assignments | LEFT JOIN | None | 15 | 0.567 | All 15 referees were retained, including unassigned referees. Referee 122 has 31 assignments. |
| [Q17](../../database/oracle/queries/Q17.sql) Match participants and game scores | multi-join | `match_id=11` | 2 | 0.568 | Two slot-score rows for match 11 show game 1 points selected by slot. Slot 1 scored 13. |
| [Q18](../../database/oracle/queries/Q18.sql) Previous and next bracket match | self-join | `stage_id=1` | 2 | 0.562 | Stage 1 has two links into the next match. Match 11 feeds slot 1 of match 13. |
| [Q19](../../database/oracle/queries/Q19.sql) Teams with prior head-to-head match | self-join | None | 89 | 0.580 | 89 head-to-head rows identify two team sides on a match. |
| [Q20](../../database/oracle/queries/Q20.sql) Payments and associated refunds | LEFT JOIN | None | 221 | 1.107 | 221 payment rows were retained, with refund data where available. BANK-351 has a PKR 50 refund against PKR 500. |
| [Q21](../../database/oracle/queries/Q21.sql) Disputes with referee decision history | multi-join | None | 55 | 0.562 | 55 dispute rows expose their review records where present. Dispute 1 was upheld. |
| [Q22](../../database/oracle/queries/Q22.sql) Sponsor entries and event placements | multi-join | `sponsor_id=1` | 4 | 0.562 | Sponsor 1 appears on four entries, including a PKR 250 entry linked to event 1. |
| [Q23](../../database/oracle/queries/Q23.sql) Events above average confirmed participation | subquery | None | 1 | 0.286 | Event 53 alone exceeds average confirmed participation with eight confirmations. |
| [Q24](../../database/oracle/queries/Q24.sql) Teams with no finalized losses in selected event | NOT EXISTS | `event_id=1` | 1 | 0.327 | Team 1 is the only team in event 1 whose search found no finalized loss. |
| [Q25](../../database/oracle/queries/Q25.sql) Players with no registrations | NOT EXISTS | None | 15 | 0.736 | 15 players have neither a recorded roster appearance nor an individual entry. |
| [Q26](../../database/oracle/queries/Q26.sql) Events whose fee exceeds average fee | scalar subquery | None | 34 | 0.729 | 34 entry fees exceed the average. Karachi Cup 2 is one at PKR 700. |
| [Q27](../../database/oracle/queries/Q27.sql) Competitors with all required league fixtures finalized | double NOT EXISTS | `league_id=55` | 1 | 0.384 | Competitor 1 in league 55 qualifies after the query finds no unfinished required fixture. |
| [Q28](../../database/oracle/queries/Q28.sql) Players in every selected required event | division equivalent | `first_id=1, second_id=3` | 10 | 0.728 | Ten players appear on registered rosters in both requested events. |
| [Q29](../../database/oracle/queries/Q29.sql) Completed tournaments with outstanding payout | EXISTS | None | 4 | 0.759 | Four completed tournaments still have an eligible pending payout. |
| [Q30](../../database/oracle/queries/Q30.sql) Matches awaiting finalization with no open disputes | correlated subquery | None | 1 | 0.367 | Match 554 is the one whose dispute window has closed with no open dispute. |
| [Q31](../../database/oracle/queries/Q31.sql) Confirmed entry count by tournament | COUNT GROUP BY | None | 56 | 0.737 | All 56 events remain visible. Event 1 has four confirmations. |
| [Q32](../../database/oracle/queries/Q32.sql) Gross confirmed fee receipts by event | SUM | None | 56 | 0.733 | All 56 events have a gross row, including zeroes. Event 35 has PKR 2,000. |
| [Q33](../../database/oracle/queries/Q33.sql) Events with more than N entries | HAVING | `minimum=3` | 56 | 0.727 | All 56 events exceed three applications. The count includes pending registrations, so it is different from confirmed slots. |
| [Q34](../../database/oracle/queries/Q34.sql) Average fee by game title | AVG | None | 2 | 0.735 | Two game titles have average fees. Valorant averages PKR 686.21. |
| [Q35](../../database/oracle/queries/Q35.sql) Maximum and minimum event prize allocation | MAX MIN | None | 55 | 0.727 | 55 events have configured allocations. The first event has both minimum and maximum at PKR 1,800. |
| [Q36](../../database/oracle/queries/Q36.sql) Finalized wins per competitor | GROUP BY | None | 18 | 0.775 | 18 competitors have finalized wins. Competitor 1 has 12. |
| [Q37](../../database/oracle/queries/Q37.sql) Referee completed match and dispute workload | aggregation | None | 14 | 0.793 | 14 assigned referees appear in the finalized-match workload. Referee 122 has 31 completed matches and nine associated cases. |
| [Q38](../../database/oracle/queries/Q38.sql) Monthly net receipts after refunds | grouping | None | 13 | 0.772 | 13 monthly buckets net recorded refunds against confirmed receipts. September 2024 shows PKR 13,750. |
| [Q39](../../database/oracle/queries/Q39.sql) Competitors entered in either of two events | UNION | `first_id=1, second_id=3` | 6 | 0.756 | Six distinct competitors entered event 1 or event 3. |
| [Q40](../../database/oracle/queries/Q40.sql) Competitors entered in both selected events | INTERSECT | `first_id=1, second_id=3` | 2 | 0.747 | Two competitors entered both events. |
| [Q41](../../database/oracle/queries/Q41.sql) Registered competitors minus confirmed competitors | MINUS | `open_id=56` | 5 | 0.756 | Five competitors in event 56 are outside the confirmed set. |
| [Q42](../../database/oracle/queries/Q42.sql) Combine fee and ticket ledger rows | UNION ALL | None | 336 | 1.897 | 336 fee or ticket records remain as separate ledger rows. |
| [Q43](../../database/oracle/queries/Q43.sql) Public finalized match results | V_PUBLIC_RESULTS | None | 170 | 1.093 | 170 public finalized results were returned. In match 11 the winner is registration 11. |
| [Q44](../../database/oracle/queries/Q44.sql) Confirmed entries and roster summary | V_CONFIRMED_ENTRIES | `event_id=1` | 4 | 0.732 | Four confirmed event 1 entries were returned. Registration 11 has a five-player roster and a PKR 600 fee snapshot. |
| [Q45](../../database/oracle/queries/Q45.sql) Event revenue breakdown | V_TOURNAMENT_REVENUE | None | 56 | 0.752 | 56 event revenue rows include gross receipts, refunds, tickets, payouts and balance. Event 1 has PKR 1,150 balance. |
| [Q46](../../database/oracle/queries/Q46.sql) Referee workload report | V_REFEREE_WORKLOAD | None | 15 | 0.735 | 15 workload rows include referee 121 with 12 finalized matches and zero reviewed disputes. |
| [Q47](../../database/oracle/queries/Q47.sql) Team participation history | V_TEAM_HISTORY | `team_id=1` | 8 | 0.732 | Team 1 has eight event history rows, including its confirmed entry in event 53. |
| [Q48](../../database/oracle/queries/Q48.sql) Pending eligible payouts | V_PENDING_PAYOUTS | None | 4 | 0.740 | Four payouts are eligible and still pending. Event 51 first-place registration 511 is due PKR 1,800. |
