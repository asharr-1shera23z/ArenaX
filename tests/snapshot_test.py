"""Only for the throwaway local test instance, using SQLite-translated fixture data."""
import runpy,sys,os
from contextlib import redirect_stdout
from io import StringIO
assert os.environ['MONGODB_DATABASE']=='arenax_isolated'
assert os.environ['MONGODB_URI']=='mongodb://127.0.0.1:28765'
source=runpy.run_path('tests/check.py')['db']
from migrate import sync,mongo,extract
class Fixture:
    def execute(self,stmt):
        if stmt!='SET TRANSACTION READ ONLY': return source.execute(stmt)
db=mongo()
v=extract(source)[0]
with db.client:
    for game in db.match_telemetry.find():
        valid=source.execute("select rr.player_id from match_participants p join registered_roster rr on rr.registration_id=p.registration_id where p.match_id=?",(game['match_id'],))
        assert sorted(x['player_id'] for x in game['players'])==sorted(x[0] for x in valid)
    for evidence in db.dispute_evidence.find():
        assert source.execute("select raised_by from disputes where dispute_id=?",(evidence['dispute_id'],)).fetchone()[0]==evidence['uploader_id']
    with redirect_stdout(StringIO()):
        sync(Fixture(),db,True)
        sync(Fixture(),db,True)
        sync(Fixture(),db,False,v)
    c=db.registration_snapshots
    filt={'registration_id':11,'version':v}
    try:
        c.update_one(filt,{'$inc':{'gross_paisa':1}})
        try: sync(Fixture(),db,False,v)
        except ValueError as err: assert 'drift' in str(err)
        else: raise AssertionError("Drift missed")
    finally: c.update_one(filt,{'$inc':{'gross_paisa':-1}})
    print('Offline relational fixture to real Mongo: retries, parity, drift detection and reference checks passed')
