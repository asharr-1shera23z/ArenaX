"""Round-robin scheduling and settlement using existing Oracle transactions."""

from datetime import UTC, timedelta
from itertools import combinations

from .db import audit, next_id, one, require, rows

SLOT = timedelta(hours=3)


def rounds_for(entries):
    """Circle schedule with one unplayed bye per round for odd fields."""
    rotation = sorted(entries)
    if len(rotation) % 2:
        rotation.append(None)
    for index in range(len(rotation) - 1):
        pairs = []
        for i in range(len(rotation) // 2):
            first, second = rotation[i], rotation[-i - 1]
            if first is not None and second is not None:
                pairs.append((second, first) if (index + i) % 2 else (first, second))
        yield pairs
        rotation = [rotation[0], rotation[-1], *rotation[1:-1]]


def tournament(cur, event, actor=None):
    event_row = one(
        cur,
        """select tournament_id, organiser_id, format, status, capacity, venue_id,
                  sys_extract_utc(start_at) start_utc,
                  sys_extract_utc(greatest(start_at, systimestamp)) first_utc,
                  case when deadline <= systimestamp then 1 else 0 end entries_closed
           from tournaments where tournament_id=:event"""
        + (" for update" if actor is not None else ""),
        event=event,
    )
    if actor is not None:
        require(event_row["organiser_id"] == actor)
    return event_row


def entrants(cur, event):
    return rows(
        cur,
        """select registration_id, competitor_id, placement
           from registrations where tournament_id=:event and status='CONFIRMED'
           order by registration_id""",
        event=event,
    )


def lock_calendar(cur, event):
    """Serialize venue and participant reservations with other league operations."""
    if event["venue_id"] is not None:
        one(
            cur,
            "select venue_id from venues where venue_id=:venue for update",
            venue=event["venue_id"],
        )
    cur.execute(
        """select player_id from players where player_id in (
               select rr.player_id from registered_roster rr join registrations r
                 on r.registration_id=rr.registration_id
               where r.tournament_id=:event and r.status='CONFIRMED'
           ) order by player_id for update""",
        event=event["tournament_id"],
    ).fetchall()


def busy_slots(cur, event):
    """Active external matches for anyone in the frozen league field or its venue."""
    return [
        slot["starts"]
        for slot in rows(
            cur,
            """select distinct sys_extract_utc(m.scheduled_at) starts
               from matches m join stages s on s.stage_id=m.stage_id
               join tournaments t on t.tournament_id=s.tournament_id
               where t.tournament_id<>:event and t.status in ('OPEN','LOCKED','IN_PROGRESS')
                 and m.status not in ('FINALIZED','BYE')
                 and (t.venue_id=:venue or exists (
                     select 1 from match_participants p
                     join registered_roster other_roster on other_roster.registration_id=p.registration_id
                     join registered_roster own_roster on own_roster.player_id=other_roster.player_id
                     join registrations own_entry on own_entry.registration_id=own_roster.registration_id
                     where p.match_id=m.match_id and own_roster.tournament_id=:event
                       and own_entry.status='CONFIRMED'
                 ))
               order by starts""",
            event=event["tournament_id"],
            venue=event["venue_id"],
        )
    ]


def available_start(start, busy):
    for reserved in busy:
        if reserved >= start + SLOT:
            break
        if reserved + SLOT > start:
            start = reserved + SLOT
    return start


def seed(cur, event, actor, request_id):
    event_id = event["tournament_id"]
    if event["status"] in ("IN_PROGRESS", "COMPLETED", "SETTLED") and generated(
        cur, event_id
    ):
        return {"status": event["status"]}
    require(
        event["status"] == "OPEN" and event["entries_closed"],
        "Registration must be closed before scheduling",
        409,
    )
    require(
        not cur.execute(
            "select 1 from stages where tournament_id=:event", event=event_id
        ).fetchone(),
        "This event already has competition stages",
        409,
    )
    entries = [row["registration_id"] for row in entrants(cur, event_id)]
    require(
        2 <= len(entries) <= event["capacity"],
        "Confirm at least two eligible entries within capacity",
        409,
    )
    (max_prize,) = cur.execute(
        "select max(placement) from prize_allocations where tournament_id=:event",
        event=event_id,
    ).fetchone()
    require(
        max_prize is None or max_prize <= len(entries),
        "A prize placement exceeds the confirmed field",
        409,
    )
    lock_calendar(cur, event)
    busy = busy_slots(cur, event)
    stage = next_id(cur)
    cur.execute(
        "insert into stages values(:stage,:event,'Round robin',1,'LEAGUE')",
        stage=stage,
        event=event_id,
    )
    serial = event["venue_id"] is not None
    start = event["first_utc"]
    for round_no, pairs in enumerate(rounds_for(entries), 1):
        cur.execute(
            "select ax_id.nextval from dual connect by level<=:count_rows",
            count_rows=len(pairs),
        )
        ids = [row[0] for row in cur]
        starts = []
        if not serial:
            start = available_start(start, busy)
        for _ in pairs:
            if serial:
                start = available_start(start, busy)
            starts.append(start)
            if serial:
                start += SLOT
        if not serial:
            start += SLOT
        cur.executemany(
            """insert into matches(match_id,stage_id,round_no,scheduled_at,best_of,status)
               values(:1,:2,:3,:4,3,'SCHEDULED')""",
            [(key, stage, round_no, at) for key, at in zip(ids, starts, strict=True)],
        )
        cur.executemany(
            "insert into match_participants(match_id,slot_no,registration_id) values(:1,:2,:3)",
            [
                (key, slot, entry)
                for key, pair in zip(ids, pairs, strict=True)
                for slot, entry in enumerate(pair, 1)
            ],
        )
    cur.execute(
        "update tournaments set status='IN_PROGRESS' where tournament_id=:event",
        event=event_id,
    )
    audit(cur, actor, "EVENT", event_id, "LEAGUE_SEED", request_id)
    return {"status": "IN_PROGRESS"}


def generated(cur, event):
    return (
        cur.execute(
            """select 1 from audit_events where entity_type='EVENT' and entity_id=:event
           and action_name='LEAGUE_SEED' fetch first 1 row only""",
            event=event,
        ).fetchone()
        is not None
    )


def get_fixtures(cur, event):
    return rows(
        cur,
        """select m.match_id, m.status, m.best_of, a.registration_id entry_a,
                  b.registration_id entry_b, r.winner_registration_id winner,
                  count(case when g.score_a>g.score_b then 1 end) games_a,
                  count(case when g.score_b>g.score_a then 1 end) games_b
           from matches m join stages s on s.stage_id=m.stage_id
           left join match_participants a on a.match_id=m.match_id and a.slot_no=1
           left join match_participants b on b.match_id=m.match_id and b.slot_no=2
           left join match_results r on r.match_id=m.match_id and r.result_id=m.final_result_id
                and m.status='FINALIZED'
           left join game_history g on g.result_id=r.result_id
           where s.tournament_id=:event and s.format='LEAGUE'
           group by m.match_id,m.status,m.best_of,a.registration_id,b.registration_id,r.winner_registration_id""",
        event=event,
    )


def table_for(entries, fixtures):
    totals = {
        row["registration_id"]: {
            **row,
            "played": 0,
            "wins": 0,
            "losses": 0,
            "games_for": 0,
            "games_against": 0,
        }
        for row in entries
    }
    valid_pairs = set()
    complete = True
    for fixture in fixtures:
        a, b, winner = fixture["entry_a"], fixture["entry_b"], fixture["winner"]
        if a not in totals or b not in totals or a == b:
            complete = False
            continue
        pair = tuple(sorted((a, b)))
        if pair in valid_pairs:
            complete = False
            continue
        valid_pairs.add(pair)
        ga, gb = fixture["games_a"], fixture["games_b"]
        if (
            fixture["status"] != "FINALIZED"
            or winner not in (a, b)
            or max(ga, gb) != fixture["best_of"] // 2 + 1
            or ga == gb
            or winner != (a if ga > gb else b)
        ):
            complete = False
            continue
        for key, wins, losses in ((a, ga, gb), (b, gb, ga)):
            totals[key]["played"] += 1
            totals[key]["wins"] += int(key == winner)
            totals[key]["losses"] += int(key != winner)
            totals[key]["games_for"] += wins
            totals[key]["games_against"] += losses
    for entry in totals.values():
        entry["points"] = 3 * entry["wins"]
        entry["game_difference"] = entry["games_for"] - entry["games_against"]
    ranked = sorted(
        totals.values(),
        key=lambda row: (
            -row["points"],
            -row["game_difference"],
            -row["games_for"],
            row["registration_id"],
        ),
    )
    for rank, entry in enumerate(ranked, 1):
        entry["rank"] = rank
    complete = (
        complete
        and len(totals) >= 2
        and valid_pairs == set(combinations(sorted(totals), 2))
    )
    return ranked, complete


def standings(cur, event):
    return table_for(entrants(cur, event), get_fixtures(cur, event))


def settle(cur, event, actor, request_id, *, automatic=False):
    event_id = event["tournament_id"]
    status = event["status"]
    if status in ("COMPLETED", "SETTLED"):
        return status
    require(status == "IN_PROGRESS", "League must be in progress", 409)
    if (
        automatic
        and cur.execute(
            """select 1 from matches m join stages s on s.stage_id=m.stage_id
           where s.tournament_id=:event and m.status<>'FINALIZED' fetch first 1 row only""",
            event=event_id,
        ).fetchone()
    ):
        return status
    require(
        not cur.execute(
            """select 1 from stages where tournament_id=:event
               and format<>'LEAGUE' fetch first 1 row only""",
            event=event_id,
        ).fetchone(),
        "League settlement requires league-only stages",
        409,
    )
    ranking, complete = standings(cur, event_id)
    unresolved = cur.execute(
        """select 1 from disputes d join matches m on m.match_id=d.match_id
           join stages s on s.stage_id=m.stage_id where s.tournament_id=:event
           and d.status<>'RESOLVED' fetch first 1 row only""",
        event=event_id,
    ).fetchone()
    if automatic and (not complete or unresolved):
        return status
    require(
        complete and not unresolved,
        "Complete all league fixtures and close disputes first",
        409,
    )
    require(
        all(entry["placement"] in (None, entry["rank"]) for entry in ranking),
        "Existing placements disagree with the verified results",
        409,
    )
    cur.executemany(
        "update registrations set placement=:1 where registration_id=:2 and tournament_id=:3",
        [(entry["rank"], entry["registration_id"], event_id) for entry in ranking],
    )
    awards = cur.execute(
        "select count(*), max(placement) from prize_allocations where tournament_id=:event",
        event=event_id,
    ).fetchone()
    require(
        not awards[0] or awards[1] <= len(ranking),
        "A prize placement has no eligible receiver",
        409,
    )
    status = "COMPLETED" if awards[0] else "SETTLED"
    cur.execute(
        "update tournaments set status=:status where tournament_id=:event",
        status=status,
        event=event_id,
    )
    audit(cur, actor, "EVENT", event_id, "LEAGUE_SETTLE", request_id)
    return status


def event_for_match(cur, match_id):
    row = one(
        cur,
        """select t.tournament_id,t.format from matches m join stages s on s.stage_id=m.stage_id
                       join tournaments t on t.tournament_id=s.tournament_id where m.match_id=:match_id""",
        match_id=match_id,
    )
    return row["tournament_id"] if row["format"] == "LEAGUE" else None


def check_schedule(cur, event, match_id, stamp):
    stamp = stamp.astimezone(UTC).replace(tzinfo=None)
    require(
        stamp >= event["start_utc"], "Schedule at or after the tournament start", 409
    )
    conflict = cur.execute(
        """select 1 from matches m join stages s on s.stage_id=m.stage_id
           join tournaments t on t.tournament_id=s.tournament_id
           where m.match_id<>:match_id and t.status in ('OPEN','LOCKED','IN_PROGRESS')
           and m.status not in ('FINALIZED','BYE')
           and sys_extract_utc(m.scheduled_at)>:window_start
           and sys_extract_utc(m.scheduled_at)<:window_end
           and (t.venue_id=:venue or exists (
                select 1 from match_participants a join registered_roster ra on ra.registration_id=a.registration_id
                join registered_roster rb on rb.player_id=ra.player_id
                join match_participants b on b.registration_id=rb.registration_id
                where a.match_id=:match_id and b.match_id=m.match_id
           ) or exists (
                select 1 from referee_assignments a join referee_assignments b on a.referee_id=b.referee_id
                where a.match_id=:match_id and b.match_id=m.match_id
           )) fetch first 1 row only""",
        match_id=match_id,
        venue=event["venue_id"],
        window_start=stamp - SLOT,
        window_end=stamp + SLOT,
    ).fetchone()
    require(
        not conflict,
        "A player, referee, or venue is already booked in that time slot",
        409,
    )


def lock_referees(cur, match_id):
    cur.execute(
        """select user_id from referees where user_id in (
           select referee_id from referee_assignments where match_id=:match_id
           ) order by user_id for update""",
        match_id=match_id,
    ).fetchall()


def check_referee(cur, match_id, referee):
    conflict = cur.execute(
        """select 1 from referee_assignments a join matches other on other.match_id=a.match_id
           join matches planned on planned.match_id=:match_id
           join stages s on s.stage_id=other.stage_id join tournaments t on t.tournament_id=s.tournament_id
           where a.referee_id=:referee and a.match_id<>:match_id
           and t.status in ('OPEN','LOCKED','IN_PROGRESS') and other.status not in ('FINALIZED','BYE')
           and other.scheduled_at>planned.scheduled_at-interval '3' hour
           and other.scheduled_at<planned.scheduled_at+interval '3' hour
           fetch first 1 row only""",
        match_id=match_id,
        referee=referee,
    ).fetchone()
    require(not conflict, "Referee is already booked in that time slot", 409)
