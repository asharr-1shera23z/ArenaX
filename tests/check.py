"""Offline checks only. Run with Python from repository root."""
import re,sys,sqlite3,xml.etree.ElementTree as ET
from pathlib import Path
sys.path[:0]=['scripts','database/migration']
from oracle_run import split_sql,params,base,capture_plan
from unittest.mock import MagicMock
from contextlib import redirect_stdout
from io import StringIO
from migrate import extract,MATCHES
from sqlglot import parse_one
db=sqlite3.connect(':memory:')
db.execute("pragma foreign_keys=on")
db.create_function('NVL',2,lambda a,b:b if a is None else a)
db.create_function('GREATEST',2,max)
db.create_function('TO_CHAR',2,lambda a,b:a)
db.create_function('SYS_EXTRACT_UTC',1,lambda a:a)
db.create_function('TO_TIMESTAMP_TZ',2,lambda a,b:a)
def translate(sql):
    sql=sql.replace(' INVISIBLE GENERATED ALWAYS', ' GENERATED ALWAYS')
    sql=sql.replace('TIMESTAMP WITH TIME ZONE','TEXT').replace('SYSTIMESTAMP','CURRENT_TIMESTAMP')
    sql=re.sub(r"TIMESTAMP '","'",sql)
    sql=re.sub(r"scheduled_at\+INTERVAL '(\d+)' MINUTE",r"datetime(scheduled_at,'+\1 minutes')",sql)
    return sql
for f in sorted(base.glob('0*.sql')):
    statements=list(split_sql(f.read_text()))
    print(f.name,len(statements))
    if f.name.startswith('02'):
        db.executescript(translate('\n'.join(x for x in statements[0].splitlines() if x.strip().startswith(('INSERT','UPDATE')))))
    if f.name[:2] in ('01','04','05'):
        for s in statements:
            if s.startswith(('CREATE SEQUENCE','ALTER')): continue
            if s.startswith('CREATE OR REPLACE VIEW'): s=s.replace('OR REPLACE ','')
            if s.startswith('CREATE TABLE matches '):
                s=s[:-1]+', FOREIGN KEY(match_id,final_result_id) REFERENCES match_results(match_id,result_id))'
            db.execute(translate(s))
    if f.name[:2]=='06':
        counts=db.execute(statements[0]).fetchall()
        assert len(counts)==35 and all(a==b for _,a,b in counts)
    if f.name[:2]=='07':
        for s in statements[2:5]: assert not db.execute(s).fetchall()
assert not db.execute("pragma foreign_key_check").fetchall()
# Each capture must display its own plan, including repeated runs in the same session.
cursor = MagicMock()
plan_cursor = cursor.connection.cursor.return_value.__enter__.return_value
plan_cursor.__iter__.return_value = [('SELECT STATEMENT',)]
plan_ids = set()
for phase in ('before', 'after'):
    with redirect_stdout(StringIO()):
        capture_plan(cursor, phase, required=True)
    explain, display = [call.args[0] for call in plan_cursor.execute.call_args_list[-2:]]
    plan_id = re.search(r"SET STATEMENT_ID = '(AX_[0-9a-f]+)'", explain)[1]
    assert plan_id not in plan_ids and f"'{plan_id}'" in display
    plan_ids.add(plan_id)
    assert not explain.endswith(';') and not display.endswith(';')
assert cursor.connection.cursor.call_count == 2
assert db.execute("""SELECT COUNT(*) FROM registrations
 WHERE tournament_id=56 AND registration_id IN (561,562) AND placement IS NULL""").fetchone() == (2,)
db.execute("SAVEPOINT placement_regression")
db.execute("UPDATE registrations SET placement=9999 WHERE registration_id=561")
try:
    db.execute("UPDATE registrations SET placement=9999 WHERE registration_id=562")
except sqlite3.IntegrityError as error:
    assert 'uq_registration_placement' in str(error), error
else:
    raise AssertionError("Duplicate placement unexpectedly accepted")
other, = db.execute("""SELECT MIN(registration_id) FROM registrations
 WHERE tournament_id<>56 AND placement IS NULL""").fetchone()
assert other is not None
assert db.execute("UPDATE registrations SET placement=9999 WHERE registration_id=?", (other,)).rowcount == 1
db.execute("ROLLBACK TO placement_regression")
db.execute("RELEASE placement_regression")
db.execute("SAVEPOINT slot_regression")
db.execute("UPDATE match_participants SET registration_id=NULL WHERE match_id=556")
assert db.execute("SELECT COUNT(*) FROM match_participants WHERE match_id=556 AND occupied_match_id IS NULL").fetchone()==(2,)
db.execute("UPDATE match_participants SET registration_id=552 WHERE match_id=556 AND slot_no=1")
try:
    db.execute("UPDATE match_participants SET registration_id=552 WHERE match_id=556 AND slot_no=2")
except sqlite3.IntegrityError as error:
    assert 'UNIQUE' in str(error), error
else:
    raise AssertionError("Duplicate competitor accepted")
result_sql = "INSERT INTO match_results VALUES(900001,556,1,553,124,125,'Test',CURRENT_TIMESTAMP)"
try:
    db.execute(result_sql)
except sqlite3.IntegrityError as error:
    assert 'FOREIGN KEY' in str(error), error
else:
    raise AssertionError("Unassigned winner accepted")
db.execute("UPDATE match_participants SET registration_id=553 WHERE match_id=556 AND slot_no=2")
db.execute(result_sql)
db.execute("ROLLBACK TO slot_regression")
db.execute("RELEASE slot_regression")
assert not db.execute("""select m.match_id from matches m join match_results x on x.result_id=m.final_result_id
 join match_games g on m.match_id=g.match_id join match_participants p on p.match_id=m.match_id
 and p.registration_id=x.winner_registration_id where p.slot_no<>case when g.score_a>g.score_b then 1 else 2 end""").fetchall()
assert not db.execute("""select * from bracket_links l join v_public_results v on v.match_id=l.source_match_id
 join match_participants p on p.match_id=l.target_match_id and p.slot_no=l.target_slot where p.registration_id<>v.winner_registration_id""").fetchall()
assert not db.execute("""select * from disputes d join matches m on m.match_id=d.match_id where datetime(d.created_at)>datetime(m.dispute_deadline)""").fetchall()
queries=sorted(base.glob('queries/Q*.sql'))
assert len(queries)==48
for path in queries:
    s=path.read_text()
    parse_one(s,read='oracle')
    rows=db.execute(translate(s.replace(' MINUS ',' EXCEPT ').replace('\nMINUS ', '\nEXCEPT ')),params).fetchall()
    assert rows,path
v,events,rows=extract(db)
assert extract(db)[0]==v
assert sorted((r['tournament_id'],r['registration_id']) for r in rows if r['status']=='CONFIRMED')==db.execute(MATCHES[0][1]).fetchall()
for k,sql in MATCHES[1:]:
    totals={}
    for r in rows:
        value=int(r['status']=='CONFIRMED') if k=='Counts' else r['gross_paisa']
        if value: totals[r['tournament_id']]=totals.get(r['tournament_id'],0)+value
    assert sorted(totals.items())==db.execute(sql).fetchall()
for path in Path('docs/design').glob('*.svg'): ET.parse(path)
for path in [*Path('docs').rglob('*.html'),*Path('.').glob('*.md')]:
    for link in re.findall(r'href="([^"]+)"|\]\(([^)]+)\)',path.read_text(encoding='utf8')):
        url=''.join(link)
        if ':' not in url and not url.startswith('#'): assert (path.parent/url.split('#')[0]).exists(),(path,url)
print("Offline fixture, translated SQL, comparison logic and links OK")
