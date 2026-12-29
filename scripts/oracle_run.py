"""Run from root with check, install, verify, queries, test or lifecycle."""
import sys,re
from connections import ROOT,oracle
base=ROOT/'database/oracle'
params=dict(title='Valorant',mode_name='LAN',term='Falcons',from_time='2024-01-01 00:00 +00:00',
            to_time='2030-01-01 00:00 +00:00',event_id=1,team_id=1,match_id=11,stage_id=1,
            sponsor_id=1,league_id=55,first_id=1,second_id=3,minimum=3,open_id=56)
def split_sql(source):
    lines=[]
    for line in source.splitlines():
        if not line.strip() or line.lstrip().startswith('--'): continue
        if line.strip()=='/':
            yield '\n'.join(lines)
            lines=[]
            continue
        lines.append(line)
        if line.endswith(';') and not re.match(r'BEGIN|DECLARE|CREATE OR REPLACE (TRIGGER|PACKAGE)',lines[0]):
            yield '\n'.join(lines)[:-1]
            lines=[]
    if lines: raise ValueError(lines[0])

def run(cur,path):
    print(path.name)
    if path.name=='02_seed.sql':
        # Keep the worksheet block as a single transaction without compiling
        # thousands of literal inserts into one anonymous PL/SQL unit.
        rows=[s.strip() for s in path.read_text().splitlines() if s.strip().startswith(('INSERT ','UPDATE '))]
        if not rows: raise ValueError('Empty seed')
        try:
            for stmt in rows: cur.execute(stmt[:-1])
        except Exception:
            cur.connection.rollback()
            raise
        cur.connection.commit()
        return
    for sql in split_sql(path.read_text()):
        binds={k:params[k] for k in re.findall(r':([a-z_]\w*)',sql) if k in params}
        cur.execute(sql,binds)
        if cur.description:
            print([c[0] for c in cur.description])
            for row in cur: print(row)
    if path.name.startswith('03'):
        errors=cur.execute("SELECT name,line,text FROM user_errors WHERE attribute='ERROR'").fetchall()
        if errors: raise RuntimeError(errors)

if __name__=='__main__':
    mode=sys.argv[1]
    files=sorted(base.glob('0*.sql'))
    with oracle() as db:
        cur=db.cursor()
        if mode=='install':
            if cur.execute("SELECT COUNT(*) FROM user_objects WHERE object_name NOT LIKE 'BIN$%'").fetchone()[0]:
                raise SystemExit("Use a fresh schema or inspect existing objects first")
            for path in files[1:6]: run(cur,path)
        elif mode=='queries':
            for path in sorted((base/'queries').glob('Q*.sql')): run(cur,path)
        else: run(cur,files[{'check':0,'verify':6,'test':7,'lifecycle':8}[mode]])
