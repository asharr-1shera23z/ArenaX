# Query center · proposed POST /api/queries/{id}/run

Expected semantics only. Capture rows, duration and interpretation after execution. Each heading gives purpose. Each route uses the indicated ID. Parameters below are example binds. Mongo snippets use this shared preamble.

~~~js
// Edit only this parameter object for the demonstration.
const p={match:11,game:1,player:1,title:"Valorant",map:"Ascent",dispute:1,from:new Date("2024-01-01"),until:new Date("2026-01-01"),source:"fixture",limit:10};
const games=db.match_telemetry;
const valorant=[{$match:{title:"Valorant"}},{$unwind:"$players"}];
~~~

## Q01 · Published open tournaments

SELECT WHERE · discover · `/api/queries/Q01/run` · Inputs none

Expected rows — published open tournaments. Empty sets are valid when filters exclude all records.

~~~sql
SELECT tournament_id,name,deadline
FROM tournaments
WHERE status='OPEN' AND deadline>SYSTIMESTAMP
ORDER BY deadline;
~~~

## Q02 · Events by game and modality

AND · discover · `/api/queries/Q02/run` · Inputs title=Valorant, mode_name=LAN

Expected rows — events by game and modality. Empty sets are valid when filters exclude all records.

~~~sql
SELECT t.name,g.name title
FROM tournaments t
JOIN game_titles g ON g.title_id=t.title_id
WHERE g.name=:title AND t.modality=:mode_name;
~~~

## Q03 · Search team names

LIKE · teams · `/api/queries/Q03/run` · Inputs term=Falcons

Expected rows — search team names. Empty sets are valid when filters exclude all records.

~~~sql
SELECT team_id,name
FROM teams
WHERE LOWER(name) LIKE '%'||LOWER(:term)||'%'
ORDER BY name;
~~~

## Q04 · Upcoming matches by date range

BETWEEN · schedule · `/api/queries/Q04/run` · Inputs from_time=2024-01-01 00:00 +00:00, to_time=2030-01-01 00:00 +00:00

Expected rows — upcoming matches by date range. Empty sets are valid when filters exclude all records.

~~~sql
SELECT match_id,scheduled_at
FROM matches
WHERE status='SCHEDULED' AND scheduled_at BETWEEN TO_TIMESTAMP_TZ(:from_time,'YYYY-MM-DD HH24:MI TZH:TZM') AND TO_TIMESTAMP_TZ(:to_time,'YYYY-MM-DD HH24:MI TZH:TZM')
ORDER BY scheduled_at;
~~~

## Q05 · Confirmed entries sorted by date

ORDER BY · registration · `/api/queries/Q05/run` · Inputs event_id=1

Expected rows — confirmed entries sorted by date. Empty sets are valid when filters exclude all records.

~~~sql
SELECT registration_id,registered_at
FROM registrations
WHERE tournament_id=:event_id AND status='CONFIRMED'
ORDER BY registered_at,registration_id;
~~~

## Q06 · Pending fee records

WHERE · finance · `/api/queries/Q06/run` · Inputs none

Expected rows — pending fee records. Empty sets are valid when filters exclude all records.

~~~sql
SELECT payment_id,registration_id,amount
FROM payments
WHERE status='PENDING';
~~~

## Q07 · Players without optional profile data

IS NULL · admin · `/api/queries/Q07/run` · Inputs none

Expected rows — players without optional profile data. Empty sets are valid when filters exclude all records.

~~~sql
SELECT player_id,gamer_tag
FROM players
WHERE birth_date IS NULL;
~~~

## Q08 · Distinct supported tournament formats

DISTINCT · filter · `/api/queries/Q08/run` · Inputs none

Expected rows — distinct supported tournament formats. Empty sets are valid when filters exclude all records.

~~~sql
SELECT DISTINCT format
FROM tournaments;
~~~

## Q09 · Uppercase gamer tags and name lengths

UPPER LENGTH · players · `/api/queries/Q09/run` · Inputs none

Expected rows — uppercase gamer tags and name lengths. Empty sets are valid when filters exclude all records.

~~~sql
SELECT UPPER(gamer_tag) tag,LENGTH(gamer_tag) tag_length
FROM players;
~~~

## Q10 · Days until entry deadline

Date functions · discover · `/api/queries/Q10/run` · Inputs none

Expected rows — days until entry deadline. Empty sets are valid when filters exclude all records.

~~~sql
SELECT name,ROUND(CAST(SYS_EXTRACT_UTC(deadline) AS DATE)-CAST(SYS_EXTRACT_UTC(SYSTIMESTAMP) AS DATE),2) days_left
FROM tournaments
WHERE status IN ('OPEN','DRAFT');
~~~

## Q11 · Format registration timestamps

TO_CHAR · receipts · `/api/queries/Q11/run` · Inputs event_id=1

Expected rows — format registration timestamps. Empty sets are valid when filters exclude all records.

~~~sql
SELECT registration_id,TO_CHAR(registered_at,'YYYY-MM-DD HH24:MI TZH:TZM') stamp
FROM registrations
WHERE tournament_id=:event_id;
~~~

## Q12 · Display missing optional fields

NVL · reports · `/api/queries/Q12/run` · Inputs none

Expected rows — display missing optional fields. Empty sets are valid when filters exclude all records.

~~~sql
SELECT gamer_tag,NVL(TO_CHAR(birth_date,'YYYY'),'Undisclosed') birth_year
FROM players;
~~~

## Q13 · Team roster with player names

INNER JOIN · teams · `/api/queries/Q13/run` · Inputs team_id=1

Expected rows — team roster with player names. Empty sets are valid when filters exclude all records.

~~~sql
SELECT t.name,p.gamer_tag,u.display_name,m.member_role
FROM teams t
JOIN roster_memberships m ON m.team_id=t.team_id
JOIN players p ON p.player_id=m.player_id
JOIN users u ON u.user_id=p.player_id
WHERE t.team_id=:team_id AND m.left_at IS NULL;
~~~

## Q14 · Tournament entries with competitor names

multi-join · registration · `/api/queries/Q14/run` · Inputs event_id=1

Expected rows — tournament entries with competitor names. Empty sets are valid when filters exclude all records.

~~~sql
SELECT r.registration_id,COALESCE(t.name,p.gamer_tag) entrant
FROM registrations r
JOIN competitors c ON c.competitor_id=r.competitor_id
LEFT JOIN teams t ON t.team_id=c.team_id
LEFT JOIN players p ON p.player_id=c.player_id
WHERE r.tournament_id=:event_id;
~~~

## Q15 · Teams including those with no registrations

LEFT JOIN · teams · `/api/queries/Q15/run` · Inputs none

Expected rows — teams including those with no registrations. Empty sets are valid when filters exclude all records.

~~~sql
SELECT t.name,COUNT(r.registration_id) entries
FROM teams t
LEFT JOIN competitors c ON c.team_id=t.team_id
LEFT JOIN registrations r ON r.competitor_id=c.competitor_id
GROUP BY t.name;
~~~

## Q16 · Referees including those without assignments

LEFT JOIN · referee · `/api/queries/Q16/run` · Inputs none

Expected rows — referees including those without assignments. Empty sets are valid when filters exclude all records.

~~~sql
SELECT f.user_id,COUNT(a.match_id) assignments
FROM referees f
LEFT JOIN referee_assignments a ON a.referee_id=f.user_id
GROUP BY f.user_id;
~~~

## Q17 · Match participants and game scores

multi-join · matches · `/api/queries/Q17/run` · Inputs match_id=11

Expected rows — match participants and game scores. Empty sets are valid when filters exclude all records.

~~~sql
SELECT p.slot_no,p.registration_id,g.game_no,CASE p.slot_no WHEN 1 THEN g.score_a ELSE g.score_b END points
FROM match_participants p
JOIN match_games g ON g.match_id=p.match_id
WHERE p.match_id=:match_id
ORDER BY g.game_no,p.slot_no;
~~~

## Q18 · Previous and next bracket match

self-join · bracket · `/api/queries/Q18/run` · Inputs stage_id=1

Expected rows — previous and next bracket match. Empty sets are valid when filters exclude all records.

~~~sql
SELECT a.match_id previous_match,b.match_id next_match,l.target_slot
FROM matches a
JOIN bracket_links l ON l.source_match_id=a.match_id
JOIN matches b ON b.match_id=l.target_match_id
WHERE a.stage_id=:stage_id;
~~~

## Q19 · Teams with prior head-to-head match

self-join · history · `/api/queries/Q19/run` · Inputs none

Expected rows — teams with prior head-to-head match. Empty sets are valid when filters exclude all records.

~~~sql
SELECT a.match_id,x.team_id team_a,y.team_id team_b
FROM match_participants a
JOIN match_participants b ON a.match_id=b.match_id AND a.slot_no<b.slot_no
JOIN registrations r ON r.registration_id=a.registration_id
JOIN registrations s ON s.registration_id=b.registration_id
JOIN competitors x ON x.competitor_id=r.competitor_id
JOIN competitors y ON y.competitor_id=s.competitor_id
JOIN matches m ON m.match_id=a.match_id
WHERE m.status='FINALIZED' AND x.team_id IS NOT NULL;
~~~

## Q20 · Payments and associated refunds

LEFT JOIN · ledger · `/api/queries/Q20/run` · Inputs none

Expected rows — payments and associated refunds. Empty sets are valid when filters exclude all records.

~~~sql
SELECT p.reference,p.amount,f.reference rebate,f.amount returned
FROM payments p
LEFT JOIN refunds f ON f.payment_id=p.payment_id;
~~~

## Q21 · Disputes with referee decision history

multi-join · disputes · `/api/queries/Q21/run` · Inputs none

Expected rows — disputes with referee decision history. Empty sets are valid when filters exclude all records.

~~~sql
SELECT d.dispute_id,d.reason,u.display_name,k.outcome,k.decided_at
FROM disputes d
LEFT JOIN dispute_decisions k ON k.dispute_id=d.dispute_id
LEFT JOIN users u ON u.user_id=k.referee_id;
~~~

## Q22 · Sponsor entries and event placements

multi-join · sponsor · `/api/queries/Q22/run` · Inputs sponsor_id=1

Expected rows — sponsor entries and event placements. Empty sets are valid when filters exclude all records.

~~~sql
SELECT s.name,r.tournament_id,r.placement,x.amount
FROM sponsors s
JOIN sponsorships x ON x.sponsor_id=s.sponsor_id
JOIN registrations r ON r.registration_id=x.registration_id
WHERE s.sponsor_id=:sponsor_id;
~~~

## Q23 · Events above average confirmed participation

subquery · analytics · `/api/queries/Q23/run` · Inputs none

Expected rows — events above average confirmed participation. Empty sets are valid when filters exclude all records.

~~~sql
SELECT tournament_id,confirmed_count
FROM v_tournament_revenue
WHERE confirmed_count>(SELECT AVG(confirmed_count)
FROM v_tournament_revenue);
~~~

## Q24 · Teams with no finalized losses in selected event

NOT EXISTS · analytics · `/api/queries/Q24/run` · Inputs event_id=1

Expected rows — teams with no finalized losses in selected event. Empty sets are valid when filters exclude all records.

~~~sql
SELECT h.team_id
FROM v_team_history h
WHERE h.tournament_id=:event_id AND h.status='CONFIRMED' AND NOT EXISTS(SELECT 1
FROM match_participants p
JOIN registrations r ON r.registration_id=p.registration_id
JOIN competitors c ON c.competitor_id=r.competitor_id
JOIN v_public_results v ON v.match_id=p.match_id
WHERE c.team_id=h.team_id AND v.tournament_id=h.tournament_id AND v.winner_registration_id<>r.registration_id);
~~~

## Q25 · Players with no registrations

NOT EXISTS · admin · `/api/queries/Q25/run` · Inputs none

Expected rows — players with no registrations. Empty sets are valid when filters exclude all records.

~~~sql
SELECT player_id
FROM players p
WHERE NOT EXISTS(SELECT 1
FROM registered_roster rr
WHERE rr.player_id=p.player_id) AND NOT EXISTS(SELECT 1
FROM competitors c
JOIN registrations r ON r.competitor_id=c.competitor_id
WHERE c.player_id=p.player_id);
~~~

## Q26 · Events whose fee exceeds average fee

scalar subquery · analytics · `/api/queries/Q26/run` · Inputs none

Expected rows — events whose fee exceeds average fee. Empty sets are valid when filters exclude all records.

~~~sql
SELECT name,entry_fee
FROM tournaments
WHERE entry_fee>(SELECT AVG(entry_fee)
FROM tournaments);
~~~

## Q27 · Competitors with all required league fixtures finalized

double NOT EXISTS · league · `/api/queries/Q27/run` · Inputs league_id=55

Expected rows — competitors with all required league fixtures finalized. Empty sets are valid when filters exclude all records.

~~~sql
WITH fixtures AS (SELECT p.registration_id,m.status
FROM stages s
JOIN matches m ON m.stage_id=s.stage_id
JOIN match_participants p ON p.match_id=m.match_id
WHERE s.format='LEAGUE' AND s.tournament_id=:league_id) SELECT r.competitor_id
FROM registrations r
WHERE r.tournament_id=:league_id AND EXISTS(SELECT 1
FROM fixtures f
WHERE f.registration_id=r.registration_id) AND NOT EXISTS(SELECT 1
FROM fixtures f
WHERE f.registration_id=r.registration_id AND f.status<>'FINALIZED');
~~~

## Q28 · Players in every selected required event

division equivalent · analytics · `/api/queries/Q28/run` · Inputs first_id=1, second_id=3

Expected rows — players in every selected required event. Empty sets are valid when filters exclude all records.

~~~sql
SELECT p.player_id
FROM players p
WHERE EXISTS(SELECT 1
FROM tournaments t
WHERE t.tournament_id IN (:first_id,:second_id)) AND NOT EXISTS(SELECT 1
FROM tournaments t
WHERE t.tournament_id IN (:first_id,:second_id) AND NOT EXISTS(SELECT 1
FROM registered_roster rr
WHERE rr.player_id=p.player_id AND rr.tournament_id=t.tournament_id));
~~~

## Q29 · Completed tournaments with outstanding payout

EXISTS · finance · `/api/queries/Q29/run` · Inputs none

Expected rows — completed tournaments with outstanding payout. Empty sets are valid when filters exclude all records.

~~~sql
SELECT t.name
FROM tournaments t
WHERE t.status='COMPLETED' AND EXISTS(SELECT 1
FROM v_pending_payouts v
WHERE v.tournament_id=t.tournament_id);
~~~

## Q30 · Matches awaiting finalization with no open disputes

correlated subquery · referee · `/api/queries/Q30/run` · Inputs none

Expected rows — matches awaiting finalization with no open disputes. Empty sets are valid when filters exclude all records.

~~~sql
SELECT m.match_id,m.dispute_deadline
FROM matches m
WHERE m.status='VERIFIED_PENDING_WINDOW' AND NOT EXISTS(SELECT 1
FROM disputes d
WHERE d.match_id=m.match_id AND d.status<>'RESOLVED');
~~~

## Q31 · Confirmed entry count by tournament

COUNT GROUP BY · dashboard · `/api/queries/Q31/run` · Inputs none

Expected rows — confirmed entry count by tournament. Empty sets are valid when filters exclude all records.

~~~sql
SELECT t.tournament_id,COUNT(r.registration_id) confirmed
FROM tournaments t
LEFT JOIN registrations r ON r.tournament_id=t.tournament_id AND r.status='CONFIRMED'
GROUP BY t.tournament_id;
~~~

## Q32 · Gross confirmed fee receipts by event

SUM · finance · `/api/queries/Q32/run` · Inputs none

Expected rows — gross confirmed fee receipts by event. Empty sets are valid when filters exclude all records.

~~~sql
SELECT t.tournament_id,NVL(SUM(p.amount),0) gross
FROM tournaments t
LEFT JOIN registrations r ON r.tournament_id=t.tournament_id
LEFT JOIN payments p ON p.registration_id=r.registration_id AND p.status='CONFIRMED'
GROUP BY t.tournament_id;
~~~

## Q33 · Events with more than N entries

HAVING · analytics · `/api/queries/Q33/run` · Inputs minimum=3

Expected rows — events with more than n entries. Empty sets are valid when filters exclude all records.

~~~sql
SELECT tournament_id,COUNT(*) entries
FROM registrations
GROUP BY tournament_id
HAVING COUNT(*)>:minimum;
~~~

## Q34 · Average fee by game title

AVG · analytics · `/api/queries/Q34/run` · Inputs none

Expected rows — average fee by game title. Empty sets are valid when filters exclude all records.

~~~sql
SELECT g.name,ROUND(AVG(t.entry_fee),2) avg_fee
FROM tournaments t
JOIN game_titles g ON g.title_id=t.title_id
GROUP BY g.name;
~~~

## Q35 · Maximum and minimum event prize allocation

MAX MIN · finance · `/api/queries/Q35/run` · Inputs none

Expected rows — maximum and minimum event prize allocation. Empty sets are valid when filters exclude all records.

~~~sql
SELECT tournament_id,MAX(amount) largest,MIN(amount) smallest
FROM prize_allocations
GROUP BY tournament_id
HAVING COUNT(*)>=1;
~~~

## Q36 · Finalized wins per competitor

GROUP BY · leaderboard · `/api/queries/Q36/run` · Inputs none

Expected rows — finalized wins per competitor. Empty sets are valid when filters exclude all records.

~~~sql
SELECT competitor_id,COUNT(*) wins
FROM v_public_results
GROUP BY competitor_id
ORDER BY wins DESC;
~~~

## Q37 · Referee completed match and dispute workload

aggregation · referee · `/api/queries/Q37/run` · Inputs none

Expected rows — referee completed match and dispute workload. Empty sets are valid when filters exclude all records.

~~~sql
SELECT a.referee_id,COUNT(DISTINCT m.match_id) completed,COUNT(DISTINCT d.dispute_id) cases
FROM referee_assignments a
JOIN matches m ON m.match_id=a.match_id
LEFT JOIN disputes d ON d.match_id=m.match_id
WHERE m.status='FINALIZED'
GROUP BY a.referee_id;
~~~

## Q38 · Monthly net receipts after refunds

grouping · finance · `/api/queries/Q38/run` · Inputs none

Expected rows — monthly net receipts after refunds. Empty sets are valid when filters exclude all records.

~~~sql
SELECT TO_CHAR(SYS_EXTRACT_UTC(recorded_at),'YYYY-MM') month_key,SUM(amount) net
FROM (SELECT recorded_at,amount
FROM payments
WHERE status='CONFIRMED'
UNION ALL SELECT recorded_at,-amount
FROM refunds
WHERE status='RECORDED')
GROUP BY TO_CHAR(SYS_EXTRACT_UTC(recorded_at),'YYYY-MM');
~~~

## Q39 · Competitors entered in either of two events

UNION · analytics · `/api/queries/Q39/run` · Inputs first_id=1, second_id=3

Expected rows — competitors entered in either of two events. Empty sets are valid when filters exclude all records.

~~~sql
SELECT competitor_id
FROM registrations
WHERE tournament_id=:first_id
UNION SELECT competitor_id
FROM registrations
WHERE tournament_id=:second_id;
~~~

## Q40 · Competitors entered in both selected events

INTERSECT · analytics · `/api/queries/Q40/run` · Inputs first_id=1, second_id=3

Expected rows — competitors entered in both selected events. Empty sets are valid when filters exclude all records.

~~~sql
SELECT competitor_id
FROM registrations
WHERE tournament_id=:first_id
INTERSECT SELECT competitor_id
FROM registrations
WHERE tournament_id=:second_id;
~~~

## Q41 · Registered competitors minus confirmed competitors

MINUS · registration · `/api/queries/Q41/run` · Inputs open_id=56

Expected rows — registered competitors minus confirmed competitors. Empty sets are valid when filters exclude all records.

~~~sql
SELECT competitor_id
FROM registrations
WHERE tournament_id=:open_id
MINUS SELECT competitor_id
FROM registrations
WHERE tournament_id=:open_id AND status='CONFIRMED';
~~~

## Q42 · Combine fee and ticket ledger rows

UNION ALL · finance · `/api/queries/Q42/run` · Inputs none

Expected rows — combine fee and ticket ledger rows. Empty sets are valid when filters exclude all records.

~~~sql
SELECT p.reference,p.amount,'FEE' kind
FROM payments p
WHERE p.status='CONFIRMED'
UNION ALL SELECT reference,price,'TICKET'
FROM tickets
WHERE status='SOLD';
~~~

## Q43 · Public finalized match results

V_PUBLIC_RESULTS · public · `/api/queries/Q43/run` · Inputs none

Expected rows — public finalized match results. Empty sets are valid when filters exclude all records.

~~~sql
SELECT *
FROM v_public_results
ORDER BY tournament_id,round_no;
~~~

## Q44 · Confirmed entries and roster summary

V_CONFIRMED_ENTRIES · organiser · `/api/queries/Q44/run` · Inputs event_id=1

Expected rows — confirmed entries and roster summary. Empty sets are valid when filters exclude all records.

~~~sql
SELECT *
FROM v_confirmed_entries
WHERE tournament_id=:event_id;
~~~

## Q45 · Event revenue breakdown

V_TOURNAMENT_REVENUE · finance · `/api/queries/Q45/run` · Inputs none

Expected rows — event revenue breakdown. Empty sets are valid when filters exclude all records.

~~~sql
SELECT v.*,gross-refunded+ticket_sales-paid_out balance
FROM v_tournament_revenue v;
~~~

## Q46 · Referee workload report

V_REFEREE_WORKLOAD · admin · `/api/queries/Q46/run` · Inputs none

Expected rows — referee workload report. Empty sets are valid when filters exclude all records.

~~~sql
SELECT *
FROM v_referee_workload;
~~~

## Q47 · Team participation history

V_TEAM_HISTORY · teams · `/api/queries/Q47/run` · Inputs team_id=1

Expected rows — team participation history. Empty sets are valid when filters exclude all records.

~~~sql
SELECT *
FROM v_team_history
WHERE team_id=:team_id;
~~~

## Q48 · Pending eligible payouts

V_PENDING_PAYOUTS · finance · `/api/queries/Q48/run` · Inputs none

Expected rows — pending eligible payouts. Empty sets are valid when filters exclude all records.

~~~sql
SELECT *
FROM v_pending_payouts;
~~~

## Q49 · Telemetry by match and game

Mongo find · match detail · `/api/queries/Q49/run` · Inputs p.game, p.match

Expected rows — telemetry by match and game. Empty sets are valid when filters exclude all records.

~~~js
games.find({match_id:p.match,game_no:p.game}).sort({result_revision:-1})
~~~

## Q50 · Stats of selected player

Mongo array filter/projection · player · `/api/queries/Q50/run` · Inputs p.limit, p.player

Expected rows — stats of selected player. Empty sets are valid when filters exclude all records.

~~~js
games.find({"players.player_id":p.player},{match_id:1,game_no:1,title:1,players:{$elemMatch:{player_id:p.player}}}).sort({recorded_at:-1}).limit(p.limit)
~~~

## Q51 · Games by title and map

Mongo find · analytics · `/api/queries/Q51/run` · Inputs p.limit, p.map, p.title

Expected rows — games by title and map. Empty sets are valid when filters exclude all records.

~~~js
games.find({title:p.title,map:p.map},{match_id:1,map:1,recorded_at:1}).sort({recorded_at:-1}).limit(p.limit)
~~~

## Q52 · Evidence for assigned dispute

Mongo find · disputes · `/api/queries/Q52/run` · Inputs p.dispute

Expected rows — evidence for assigned dispute. Empty sets are valid when filters exclude all records.

~~~js
db.dispute_evidence.find({dispute_id:p.dispute},{file_ref:0}).sort({uploaded_at:1})
~~~

## Q53 · Player activity by date range

Mongo range/sort · admin · `/api/queries/Q53/run` · Inputs p.from, p.limit, p.player, p.until

Expected rows — player activity by date range. Empty sets are valid when filters exclude all records.

~~~js
db.player_activity.find({player_id:p.player,occurred_at:{$gte:p.from,$lt:p.until}},{event_type:1,occurred_at:1}).sort({occurred_at:-1}).limit(p.limit)
~~~

## Q54 · Recent telemetry records by source

Mongo sort/limit · admin · `/api/queries/Q54/run` · Inputs p.limit, p.source

Expected rows — recent telemetry records by source. Empty sets are valid when filters exclude all records.

~~~js
games.find({source:p.source},{players:0}).sort({recorded_at:-1}).limit(p.limit)
~~~

## Q55 · Total kills per Valorant player

unwind/group/sort · stats · `/api/queries/Q55/run` · Inputs none

Expected rows — total kills per valorant player. Empty sets are valid when filters exclude all records.

~~~js
games.aggregate([...valorant,{$group:{_id:"$players.player_id",kills:{$sum:"$players.kills"}}},{$sort:{kills:-1,_id:1}}])
~~~

## Q56 · Kill/death ratio (zero deaths handled)

aggregation/project · stats · `/api/queries/Q56/run` · Inputs none

Expected rows — kill/death ratio (zero deaths handled). Empty sets are valid when filters exclude all records.

~~~js
games.aggregate([...valorant,{$group:{_id:"$players.player_id",k:{$sum:"$players.kills"},d:{$sum:"$players.deaths"}}},{$project:{kd:{$cond:[{$eq:["$d",0]},null,{$divide:["$k","$d"]}]}}}])
~~~

## Q57 · Average assists per player per game

aggregation · stats · `/api/queries/Q57/run` · Inputs none

Expected rows — average assists per player per game. Empty sets are valid when filters exclude all records.

~~~js
games.aggregate([...valorant,{$group:{_id:"$players.player_id",mean:{$avg:"$players.assists"}}}])
~~~

## Q58 · Most played maps by title

group/count · analytics · `/api/queries/Q58/run` · Inputs none

Expected rows — most played maps by title. Empty sets are valid when filters exclude all records.

~~~js
games.aggregate([{$group:{_id:{title:"$title",map:"$map"},games:{$sum:1}}},{$sort:{games:-1}}])
~~~

## Q59 · Tekken rounds won by player/character

match/unwind/group · stats · `/api/queries/Q59/run` · Inputs none

Expected rows — tekken rounds won by player/character. Empty sets are valid when filters exclude all records.

~~~js
games.aggregate([{$match:{title:"Tekken 8"}},{$unwind:"$players"},{$group:{_id:{player:"$players.player_id",character:"$players.character"},rounds:{$sum:"$players.rounds_won"}}}])
~~~

## Q60 · Evidence counts by type and dispute

group · dispute analytics · `/api/queries/Q60/run` · Inputs none

Expected rows — evidence counts by type and dispute. Empty sets are valid when filters exclude all records.

~~~js
db.dispute_evidence.aggregate([{$group:{_id:{dispute:"$dispute_id",kind:"$evidence_type"},files:{$sum:1}}}])
~~~
