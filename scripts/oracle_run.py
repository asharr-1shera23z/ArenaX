"""Run the Oracle foundation and recovery commands from the repository root."""
import argparse
import re
from time import monotonic
from uuid import uuid4

from oracledb import DatabaseError

from connections import ROOT,oracle
from oracle_slots import migrate_slots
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

def report_storage(cur):
    for tablespace, used, limit in cur.execute(
        "SELECT tablespace_name, bytes, max_bytes FROM user_ts_quotas ORDER BY tablespace_name"
    ):
        cap = f"{limit / 2**20:.3f} MiB" if limit >= 0 else "unlimited"
        headroom = f", {(limit - used) / 2**20:.3f} MiB remaining" if limit >= 0 else ""
        print(f"Quota {tablespace}: {used / 2**20:.3f} MiB / {cap}{headroom}", flush=True)
    allocated, = cur.execute("SELECT NVL(SUM(bytes), 0) FROM user_segments").fetchone()
    print(f"Allocated schema segments: {allocated / 2**20:.3f} MiB", flush=True)


def run_seed(cur, path):
    # Execute the worksheet's DML in one transaction without compiling its large block.
    rows = [(line_no, line.strip()) for line_no, line in
            enumerate(path.read_text().splitlines(), 1)
            if line.strip().startswith(("INSERT ", "UPDATE "))]
    if not rows:
        raise ValueError("Empty seed")
    started = monotonic()
    operation = "preflight"
    try:
        print(f"Seed: 0/{len(rows)} statements", flush=True)
        report_storage(cur)
        for number, (line_no, statement) in enumerate(rows, 1):
            operation = f"statement {number}/{len(rows)}, {path.name}:{line_no}"
            cur.execute(statement[:-1])
            if number % 100 == 0 or number == len(rows):
                print(f"Seed: {number}/{len(rows)} statements in {monotonic() - started:.1f}s",
                      flush=True)
                operation = f"quota check after statement {number}"
                report_storage(cur)
        operation = "commit"
        cur.connection.commit()
    except (Exception, KeyboardInterrupt):
        cur.connection.rollback()
        print(f"Seed failed at {operation} after {monotonic() - started:.1f}s. Rolled back.",
              flush=True)
        raise
    print(f"Seed committed in {monotonic() - started:.1f}s", flush=True)


def run(cur,path):
    print(path.name)
    if path.name=='02_seed.sql':
        run_seed(cur, path)
        return
    for sql in split_sql(path.read_text()):
        binds={k:params[k] for k in re.findall(r':([a-z_]\w*)',sql) if k in params}
        cur.execute(sql,binds)
        if cur.description:
            print([c[0] for c in cur.description])
            if path.name == '07_tests.sql' and sql.startswith('SELECT') and 'RETIRED' not in sql:
                violations = cur.fetchall()
                if violations:
                    raise RuntimeError(f"Integrity check returned unexpected rows: {violations}")
            elif path.name == '06_counts.sql':
                counts = cur.fetchall()
                for row in counts:
                    print(row)
                if len(counts) != 35 or any(actual != expected for _, actual, expected in counts):
                    raise RuntimeError("Seed row counts differ from the expected baseline")
            else:
                for row in cur: print(row)
    if path.name.startswith('03'):
        errors=cur.execute("SELECT name,line,text FROM user_errors WHERE attribute='ERROR'").fetchall()
        if errors: raise RuntimeError(errors)
    if path.name == '04_views.sql':
        names = {name.upper() for name in re.findall(
            r'^CREATE OR REPLACE VIEW (\w+)', path.read_text(), re.M)}
        valid = {name for name, in cur.execute(
            "SELECT object_name FROM user_objects WHERE object_type='VIEW' AND status='VALID'")}
        if names - valid:
            raise RuntimeError(f"Missing or invalid views: {sorted(names - valid)}")
    if path.name in ('07_tests.sql', '08_lifecycle.sql'):
        print(f"PASS: {path.name} finished and rolled back")

def placement_state(cur):
    old = cur.execute("""
        SELECT c.constraint_name, c.status
        FROM user_constraints c JOIN user_cons_columns k
          ON k.constraint_name = c.constraint_name AND k.table_name = c.table_name
        WHERE c.table_name = 'REGISTRATIONS' AND c.constraint_type = 'U'
        GROUP BY c.constraint_name, c.status
        HAVING COUNT(*) = 2
           AND SUM(CASE WHEN k.column_name IN ('TOURNAMENT_ID', 'PLACEMENT') THEN 1 ELSE 0 END) = 2
        """).fetchall()
    replacement = cur.execute("""
        SELECT table_name, uniqueness, status FROM user_indexes
        WHERE index_name = 'UQ_REGISTRATION_PLACEMENT'
        """).fetchone()
    if replacement:
        expressions = cur.execute("""
            SELECT column_expression FROM user_ind_expressions
            WHERE index_name = 'UQ_REGISTRATION_PLACEMENT' ORDER BY column_position
            """).fetchall()
        normalize = lambda value: re.sub(r'[\s"]+', '', value.upper()).replace('ELSENULLEND', 'END')
        expected = [f"CASEWHENPLACEMENTISNOTNULLTHEN{column}END"
                    for column in ('TOURNAMENT_ID', 'PLACEMENT')]
        if (replacement != ('REGISTRATIONS', 'UNIQUE', 'VALID') or
                [normalize(expr) for expr, in expressions] != expected):
            raise SystemExit("Existing UQ_REGISTRATION_PLACEMENT has an unexpected definition")
    return old, bool(replacement)


def migrate_placement(cur):
    old, replacement = placement_state(cur)
    if not old and replacement:
        print("Registration placement migration already applied.")
        return
    if len(old) != 1 or old[0][1] != 'ENABLED':
        raise SystemExit("Expected exactly one enabled legacy registration placement constraint")
    constraint_name = old[0][0]
    if not replacement:
        ddl = next(stmt for stmt in split_sql((base / '01_schema.sql').read_text())
                   if stmt.startswith('CREATE UNIQUE INDEX uq_registration_placement'))
        cur.execute(ddl)
        _, replacement = placement_state(cur)
        if not replacement:
            raise SystemExit("Replacement placement index did not validate")
    # Install the new protection first. If DROP fails, the schema remains protected
    # and this command can retry without recreating the index.
    quoted_name = constraint_name.replace('"', '""')
    cur.execute(f'ALTER TABLE registrations DROP CONSTRAINT "{quoted_name}"')
    if placement_state(cur) != ([], True):
        raise RuntimeError("Unexpected registration placement metadata after migration")
    print(f"Replaced REGISTRATIONS constraint {constraint_name} with UQ_REGISTRATION_PLACEMENT")
    report_storage(cur)


def require_empty_seed_tables(cur):
    tables = re.findall(r'^CREATE TABLE (\w+)', (base / '01_schema.sql').read_text(), re.M)
    counts = cur.execute(" UNION ALL ".join(
        f"SELECT '{table}', COUNT(*) FROM {table}" for table in tables
    )).fetchall()
    nonempty = [(table, count) for table, count in counts if count]
    if nonempty:
        raise SystemExit(f"Resume requires empty seed tables. Found rows: {nonempty}")
    print(f"Verified {len(counts)} empty seed tables.", flush=True)


def capture_plan(cur, label, *, required=False, exclude_capacity=False):
    print(f"Execution plan ({label})", flush=True)
    explain, display = split_sql((base / 'optional/plan.sql').read_text())
    if exclude_capacity:
        explain = explain.replace('SELECT COUNT(*)', 'SELECT /*+ NO_INDEX(r AX_CAPACITY) */ COUNT(*)')
    # A fresh statement ID prevents display of an earlier plan across DDL changes.
    plan_id = "AX_" + uuid4().hex[:20]
    step = 'EXPLAIN PLAN'
    try:
        with cur.connection.cursor() as plan_cur:
            plan_cur.execute(explain.replace("'AX_CAPACITY_TEST'", f"'{plan_id}'"))
            step = 'DBMS_XPLAN.DISPLAY'
            plan_cur.execute(display.replace("'AX_CAPACITY_TEST'", f"'{plan_id}'"))
            lines = [line or '' for line, in plan_cur]
            print('\n'.join(lines), flush=True)
            if not any('SELECT STATEMENT' in line for line in lines):
                raise RuntimeError("No SELECT execution plan returned")
            return lines
    except (DatabaseError, RuntimeError) as error:
        print(f"Plan failed at {step} ({label}): {error}", flush=True)
        if required:
            raise


def run_queries(cur, first, last):
    if not 1 <= first <= last <= 48:
        raise SystemExit("Choose an inclusive query range within 1 to 48")
    for number in range(first, last + 1):
        path = base / 'queries' / f'Q{number:02}.sql'
        sql, = split_sql(path.read_text())
        binds = {key: params[key] for key in re.findall(r':([a-z_]\w*)', sql) if key in params}
        print(path.name, 'filters', binds, flush=True)
        start = monotonic()
        cur.execute(sql, binds)
        rows = cur.fetchall()
        elapsed = monotonic() - start
        print([column[0] for column in cur.description])
        for row in rows:
            print(row)
        print(f"{len(rows)} rows, execute and fetch {elapsed:.3f}s", flush=True)


def resume(cur, files):
    if placement_state(cur) != ([], True):
        raise SystemExit("Apply migrate-placement before resuming")
    require_empty_seed_tables(cur)
    index_names = re.findall(r'^CREATE INDEX (\w+)', files[5].read_text(), re.M)
    existing_indexes = {name.lower() for name, in cur.execute("SELECT index_name FROM user_indexes")}
    if existing_indexes.intersection(index_names):
        raise SystemExit("Access indexes already exist. Inspect state before resuming.")
    for path in files[2:5]:
        run(cur, path)
        report_storage(cur)
    capture_plan(cur, "before access indexes")
    run(cur, files[5])
    report_storage(cur)
    capture_plan(cur, "after access indexes")
    run(cur, files[6])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('check', 'install', 'migrate-placement', 'resume',
                                         'verify', 'queries', 'test', 'lifecycle', 'placement-test',
                                         'storage', 'plan', 'plan-compare', 'migrate-slots', 'slot-test'))
    parser.add_argument('--first', type=int, default=1)
    parser.add_argument('--last', type=int, default=48)
    args = parser.parse_args()
    mode = args.mode
    files=sorted(base.glob('0*.sql'))
    with oracle() as db:
        cur=db.cursor()
        if mode=='install':
            if cur.execute("SELECT COUNT(*) FROM user_objects WHERE object_name NOT LIKE 'BIN$%'").fetchone()[0]:
                raise SystemExit("Use a fresh schema or inspect existing objects first")
            for path in files[1:6]:
                if path.name == '05_indexes.sql':
                    capture_plan(cur, "before access indexes")
                run(cur,path)
                report_storage(cur)
            capture_plan(cur, "after access indexes")
        elif mode == 'migrate-slots':
            migrate_slots(cur, base / '01_schema.sql')
            report_storage(cur)
        elif mode == 'slot-test':
            run(cur, base / 'tests/match_slots.sql')
        elif mode == 'plan':
            capture_plan(cur, 'current indexes', required=True)
        elif mode == 'plan-compare':
            baseline = capture_plan(cur, 'AX_CAPACITY excluded by NO_INDEX',
                                    required=True, exclude_capacity=True)
            indexed = capture_plan(cur, 'current indexes', required=True)
            if any('| AX_CAPACITY' in line for line in baseline):
                raise RuntimeError('Comparison failed to exclude AX_CAPACITY')
            if not any('| AX_CAPACITY' in line for line in indexed):
                raise RuntimeError('Optimizer did not select AX_CAPACITY')
            db.rollback()
        elif mode == 'migrate-placement':
            migrate_placement(cur)
        elif mode == 'resume':
            resume(cur, files)
        elif mode == 'storage':
            report_storage(cur)
        elif mode == 'placement-test':
            run(cur, base / 'tests/registration_placement.sql')
        elif mode=='queries':
            run_queries(cur, args.first, args.last)
        else: run(cur,files[{'check':0,'verify':6,'test':7,'lifecycle':8}[mode]])
