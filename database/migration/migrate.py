"""Run sync, verify, or a joint read-only Oracle comparison session."""
import argparse
from datetime import datetime, timezone
from time import perf_counter
import hashlib,json,sys,logging
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from connections import ROOT,oracle,mongo
from pymongo import UpdateOne

EVENTS="SELECT tournament_id,name,status,capacity,title_id FROM tournaments ORDER BY tournament_id"
ENTRIES="""SELECT r.registration_id,r.tournament_id,r.competitor_id,r.status,r.fee_snapshot*100,
 NVL((SELECT SUM(p.amount)*100 FROM payments p WHERE p.registration_id=r.registration_id AND p.status='CONFIRMED'),0)
 FROM registrations r ORDER BY r.registration_id"""
ROSTER="SELECT registration_id,player_id FROM registered_roster ORDER BY registration_id,player_id"
MATCHES=[
 ("IDs","SELECT tournament_id,registration_id FROM registrations WHERE status='CONFIRMED' ORDER BY tournament_id,registration_id"),
 ("Counts","SELECT tournament_id,COUNT(*) FROM registrations WHERE status='CONFIRMED' GROUP BY tournament_id ORDER BY tournament_id"),
 ("Gross PKR paisa","SELECT r.tournament_id,SUM(p.amount)*100 FROM payments p JOIN registrations r ON r.registration_id=p.registration_id WHERE p.status='CONFIRMED' GROUP BY r.tournament_id ORDER BY r.tournament_id")]
def extract(cur):
    events=[dict(zip('tournament_id name status capacity title_id'.split(),row)) for row in cur.execute(EVENTS)]
    entries=[dict(zip('registration_id tournament_id competitor_id status fee_paisa gross_paisa'.split(),row),players=[]) for row in cur.execute(ENTRIES)]
    by_id={r['registration_id']:r for r in entries}
    valid={t['tournament_id'] for t in events}
    if not valid or len(by_id)!=len(entries): raise ValueError('Empty source or duplicate ID')
    for r,p in cur.execute(ROSTER): by_id[r]['players'].append(p)
    for r in entries:
        if r['tournament_id'] not in valid: raise ValueError('Orphan entry')
        for k in ('fee_paisa','gross_paisa'):
            if r[k]<0 or int(r[k])!=r[k]: raise ValueError('Invalid money')
            r[k]=int(r[k])
        if r['status']=='CONFIRMED' and (not r['players'] or r['gross_paisa']!=r['fee_paisa']):
            raise ValueError(f"Invalid confirmation {r['registration_id']}")
    version='v1-'+hashlib.sha256(json.dumps([events,entries],sort_keys=True).encode()).hexdigest()
    return version,events,entries

def pipelines(version):
    confirmed={'version':version,'status':'CONFIRMED'}
    return [
      [{'$match':confirmed},{'$sort':{'tournament_id':1,'registration_id':1}},
       {'$project':{'_id':0,'k':'$tournament_id','v':'$registration_id'}}],
      *[[{'$match':cond},{'$group':{'_id':'$tournament_id','v':{'$sum':value}}},
         {'$sort':{'_id':1}},{'$project':{'_id':0,'k':'$_id','v':1}}]
        for cond,value in [(confirmed,1),({'version':version,'gross_paisa':{'$gt':0}},'$gross_paisa')]]]

def check_fixture_links(cur, db):
    """Cross-check only ArenaX demo records. Live uploads have separate access policies."""
    lineups = {}
    for match_id, player_id in cur.execute("""
        SELECT p.match_id, rr.player_id
        FROM match_participants p
        JOIN registered_roster rr ON rr.registration_id=p.registration_id
    """):
        lineups.setdefault(match_id, set()).add(player_id)
    games = set(cur.execute("""
        SELECT r.match_id, h.game_no, r.revision_no, g.name
        FROM game_history h JOIN match_results r ON r.result_id=h.result_id
        JOIN matches m ON m.match_id=r.match_id JOIN stages s ON s.stage_id=m.stage_id
        JOIN tournaments t ON t.tournament_id=s.tournament_id
        JOIN game_titles g ON g.title_id=t.title_id
    """))
    cases = set(cur.execute("SELECT dispute_id, raised_by FROM disputes"))
    for number in range(1, 55):
        game = db.match_telemetry.find_one({"_id": f"game-{number}"})
        case = db.dispute_evidence.find_one({"_id": f"case-{number}"})
        activity = db.player_activity.find_one({"_id": f"activity-{number}"})
        if not all((game, case, activity)):
            raise ValueError(f"Missing Mongo fixture group {number}")
        match_id = game["match_id"]
        key = (match_id, game["game_no"], game["result_revision"], game["title"])
        players = [p["player_id"] for p in game["players"]]
        if key not in games or set(players) != lineups.get(match_id) or len(players) != len(set(players)):
            raise ValueError(f"Game or lineup mismatch for match {match_id}")
        if (case["dispute_id"], case["uploader_id"]) not in cases:
            raise ValueError(f"Unexpected dispute or uploader for case {number}")
        if activity["metadata"]["match_id"] != match_id or activity["player_id"] not in players:
            raise ValueError(f"Activity mismatch for match {match_id}")


def sync(cur,db,write,expected=None,*,baseline=False,emit=print):
    started = perf_counter()
    cur.execute("SET TRANSACTION READ ONLY")
    version,events,entries=extract(cur)
    emit(version)
    if expected and version!=expected: raise ValueError("Oracle changed since sync")
    if baseline:
        if (len(events),len(entries)) != (56,229):
            raise ValueError("Source differs from Ashar's approved 56/229 baseline")
        check_fixture_links(cur, db)
    report = {"version":version, "collections":{}, "comparisons":[]}
    for name,rows,key in [('tournament_snapshots',events,'tournament_id'),('registration_snapshots',entries,'registration_id')]:
        col=db[name]
        if not any(i.get('unique') and list(dict(i['key']))==['version',key] for i in col.index_information().values()):
            raise RuntimeError('Run Mongo setup first')
        docs=[dict(row,version=version) for row in rows]
        metrics = {"documents":len(docs)}
        if write and docs:
            result=col.bulk_write([UpdateOne({'version':version,key:d[key]},{'$setOnInsert':d},upsert=True) for d in docs])
            logging.info('%s %s inserted=%d existing=%d',version,name,result.upserted_count,result.matched_count)
            metrics.update(inserted=result.upserted_count, existing=result.matched_count)
        actual=list(col.find({'version':version},{'_id':0}).sort(key,1))
        if actual!=docs:
            different={d[key] for d in actual+docs if d not in actual or d not in docs}
            raise ValueError(f"{name} drift IDs {sorted(different)}")
        metrics["exact_match"] = True
        report["collections"][name] = metrics
        emit(name, metrics)
    ok=True
    for (label,sql),pipe in zip(MATCHES,pipelines(version)):
        before = perf_counter()
        left=[tuple(row) for row in cur.execute(sql)]
        oracle_ms = (perf_counter() - before) * 1000
        before = perf_counter()
        right=[(x['k'],x['v']) for x in db.registration_snapshots.aggregate(pipe)]
        mongo_ms = (perf_counter() - before) * 1000
        report["comparisons"].append(dict(label=label,sql=sql,pipeline=pipe,oracle=left,mongodb=right,
                                           oracle_ms=oracle_ms,mongodb_ms=mongo_ms,match=left==right))
        emit(label,'Oracle',left,'MongoDB',right,'MATCH',left==right)
        ok &= left==right
    if not ok: raise RuntimeError('Comparison failed')
    logging.info('%s verified',version)
    report["elapsed_seconds"] = perf_counter() - started
    return report


def joint(conn, db, directory, *, baseline=True, emit=print):
    """Use independent read transactions to detect changes between passes."""
    version = None
    for phase in ("initial", "retry", "verify"):
        with conn.cursor() as cursor:
            try:
                report = sync(cursor, db, phase != "verify", version, baseline=baseline, emit=emit)
            finally:
                conn.rollback()
        version = report["version"]
        report.update(phase=phase, oracle_server=conn.version, mongo_server=db.client.server_info()["version"],
                      database=db.name, completed_utc=datetime.now(timezone.utc).isoformat())
        if phase == "retry" and any(item["inserted"] for item in report["collections"].values()):
            raise RuntimeError("Retry inserted documents. Check concurrent writes or deleted snapshots.")
        temporary = directory / f"{phase}.tmp"
        temporary.write_text(json.dumps(report, indent=2), encoding="utf-8")
        temporary.replace(directory / f"{phase}.json")
    emit("Joint verification passed", version)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["sync","verify","joint"])
    parser.add_argument("version", nargs="?")
    args = parser.parse_args()
    if args.mode == "joint" and args.version:
        parser.error("joint pins the first extraction automatically")
    (ROOT / "evidence").mkdir(exist_ok=True)
    logging.basicConfig(filename=ROOT/'evidence/migration.log',level=logging.INFO,format='%(asctime)s %(message)s')
    try:
        db=mongo()
        with db.client,oracle() as conn:
            if args.mode == "joint":
                directory = ROOT / "evidence" / datetime.now(timezone.utc).strftime("joint-%Y%m%dT%H%M%S%fZ")
                directory.mkdir()
                print(directory)
                joint(conn, db, directory)
            else:
                sync(conn.cursor(),db,args.mode=='sync',args.version)
    except BaseException as exc:
        logging.error('Failed %s',type(exc).__name__)
        raise
