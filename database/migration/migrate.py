"""python database/migration/migrate.py sync | verify [previous-version]"""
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

def sync(cur,db,write,expected=None):
    cur.execute("SET TRANSACTION READ ONLY")
    version,events,entries=extract(cur)
    print(version)
    if expected and version!=expected: raise ValueError("Oracle changed since sync")
    for name,rows,key in [('tournament_snapshots',events,'tournament_id'),('registration_snapshots',entries,'registration_id')]:
        col=db[name]
        if not any(i.get('unique') and list(dict(i['key']))==['version',key] for i in col.index_information().values()):
            raise RuntimeError('Run Mongo setup first')
        docs=[dict(row,version=version) for row in rows]
        if write and docs:
            result=col.bulk_write([UpdateOne({'version':version,key:d[key]},{'$setOnInsert':d},upsert=True) for d in docs])
            logging.info('%s %s inserted=%d existing=%d',version,name,result.upserted_count,result.matched_count)
        actual=list(col.find({'version':version},{'_id':0}).sort(key,1))
        if actual!=docs:
            different={d[key] for d in actual+docs if d not in actual or d not in docs}
            raise ValueError(f"{name} drift IDs {sorted(different)}")
    ok=True
    for (label,sql),pipe in zip(MATCHES,pipelines(version)):
        left=[tuple(row) for row in cur.execute(sql)]
        right=[(x['k'],x['v']) for x in db.registration_snapshots.aggregate(pipe)]
        print(label,'Oracle',left,'MongoDB',right,'MATCH',left==right)
        ok &= left==right
    if not ok: raise RuntimeError('Comparison failed')
    logging.info('%s verified',version)

if __name__=='__main__':
    logging.basicConfig(filename=ROOT/'evidence/migration.log',level=logging.INFO,format='%(asctime)s %(message)s')
    if sys.argv[1:] == [] or sys.argv[1] not in ('sync','verify'): raise SystemExit(__doc__)
    try:
        db=mongo()
        with db.client,oracle() as conn:
            sync(conn.cursor(),db,sys.argv[1]=='sync',next(iter(sys.argv[2:]),None))
    except BaseException as exc:
        logging.error('Failed %s',type(exc).__name__)
        raise
