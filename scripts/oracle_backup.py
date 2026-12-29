"""Export the shared Oracle fixture and verify deterministic restoration."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import runpy

from oracledb import connect
from dotenv import dotenv_values

from connections import ROOT, oracle
from oracle_last_slot import identity
from oracle_run import base, capture_plan, run, split_sql


def normalize(value, kind):
    if value is None:
        return None
    if kind == 'DB_TYPE_NUMBER':
        return format(Decimal(str(value)).normalize(), 'f')
    if kind.startswith(('DB_TYPE_DATE', 'DB_TYPE_TIMESTAMP')):
        stamp = datetime.fromisoformat(str(value))
        if stamp.tzinfo:
            stamp = stamp.astimezone(timezone.utc).replace(tzinfo=None)
        return stamp.isoformat(timespec='microseconds')
    if isinstance(value, str):
        return value
    raise ValueError(f"Unexpected Oracle column type {kind}")


def canonical_rows(cursor, types):
    return sorted((tuple(normalize(value, kind) for value, kind in zip(row, types))
                   for row in cursor), key=lambda row: json.dumps(row, ensure_ascii=True))


def ddl_manifest():
    return {path.name: hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            for path in sorted(base.glob('0[1-6]_*.sql'))}


def read_oracle(db):
    with db.cursor() as cur:
        cur.arraysize = 1000
        cur.prefetchrows = 1001
        cur.execute("ALTER SESSION SET TIME_ZONE='+00:00'")
        cur.execute('SET TRANSACTION READ ONLY')
        counts, = split_sql((base / '06_counts.sql').read_text())
        tables = {}
        for table, actual, _ in sorted(cur.execute(counts).fetchall()):
            # Names come from the versioned count manifest. Invisible columns are derived.
            cur.execute(f'SELECT * FROM {table}', fetch_decimals=True)
            columns = [col.name.lower() for col in cur.description]
            types = [col.type_code.name for col in cur.description]
            values = canonical_rows(cur, types)
            if len(values) != actual:
                raise RuntimeError(f"Inconsistent read for {table}")
            tables[table] = [columns, types, values]
        return tables


def compare(expected, actual):
    # JSON produces lists for both Python lists and tuples.
    different = [table for table in sorted(expected.keys() | actual.keys())
                 if json.dumps(expected.get(table)) != json.dumps(actual.get(table))]
    if different:
        raise RuntimeError(f"Row or column differences in {', '.join(different)}")
    print(f"Exact match of {sum(len(t[2]) for t in actual.values())} visible rows "
          f"across {len(actual)} tables.")


def verify_rebuild(snapshot):
    if snapshot['manifest'] != ddl_manifest():
        raise SystemExit("Use the matching version of the schema and seed scripts")
    # Use the existing SQLite rebuild, integrity and retrieval checks.
    fixture = runpy.run_path(str(ROOT / 'tests/check.py'))['db']
    counts, = split_sql((base / '06_counts.sql').read_text())
    expected_tables = {table for table, _, _ in fixture.execute(counts)}
    if set(snapshot['tables']) != expected_tables:
        raise RuntimeError("Snapshot table inventory does not match the full fixture")
    with fixture:
        tables = {}
        for table, (columns, types, _) in snapshot['tables'].items():
            if len(columns) != len(types) or any(not re.fullmatch('[a-z][a-z0-9_]*', c) for c in columns):
                raise RuntimeError(f"Unexpected snapshot column metadata for {table}")
            rows = fixture.execute(f"SELECT {','.join(columns)} FROM {table}")
            tables[table] = [columns, types, canonical_rows(rows, types)]
        compare(snapshot['tables'], tables)
    fixture.close()
    print("Verified fixture rebuild on SQLite. Oracle restoration requires a separate owner.")


def restore_disposable(snapshot):
    verify_rebuild(snapshot)
    path = ROOT / '.env.oracle-disposable'
    config = dotenv_values(path, interpolate=False) if path.is_file() else {}
    keys = ('ORACLE_USER', 'ORACLE_PASSWORD', 'ORACLE_DSN')
    if config.get('DISPOSABLE_ORACLE') != 'YES' or not all(config.get(k) for k in keys):
        raise SystemExit("Configure a separate empty owner in .env.oracle-disposable")
    with oracle() as source:
        working = identity(source)
    if config[keys[0]].upper() == working[2].upper():
        raise SystemExit("Use a separate Oracle account with a different schema owner")
    with connect(user=config[keys[0]], password=config[keys[1]], dsn=config[keys[2]],
                 tcp_connect_timeout=12) as target:
        if identity(target)[2] == working[2]:
            raise SystemExit("Refusing to restore to the working owner")
        with target.cursor() as cur:
            if cur.execute("SELECT COUNT(*) FROM user_objects WHERE object_name NOT LIKE 'BIN$%'").fetchone()[0]:
                raise SystemExit("Restore needs an empty disposable schema")
            for path in sorted(base.glob('0[1-5]_*.sql')):
                if path.name == '05_indexes.sql':
                    capture_plan(cur, 'disposable restore before access indexes')
                run(cur, path)
            capture_plan(cur, 'disposable restore after access indexes')
        target.rollback()
        compare(snapshot['tables'], read_oracle(target))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('export', 'verify-source', 'verify-rebuild', 'restore-disposable'))
    parser.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.mode == 'export':
        output = args.file.resolve()
        if output.parent != (ROOT / 'evidence').resolve():
            raise SystemExit("Export to the private, ignored evidence directory")
        with oracle() as db:
            tables = read_oracle(db)
        with output.open('x', encoding='utf-8') as handle:
            json.dump({'manifest': ddl_manifest(), 'tables': tables}, handle, ensure_ascii=True)
        print(f"Saved private logical snapshot to {output.name}.")
    else:
        snapshot = json.loads(args.file.read_text(encoding='utf-8'))
        if args.mode == 'verify-source':
            with oracle() as db:
                compare(snapshot['tables'], read_oracle(db))
        elif args.mode == 'verify-rebuild':
            verify_rebuild(snapshot)
        else:
            restore_disposable(snapshot)
