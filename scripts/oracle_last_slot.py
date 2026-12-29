"""Commit a two-session last-slot race only in an explicitly configured disposable schema."""
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from threading import Event

from dotenv import dotenv_values
from oracledb import DatabaseError, connect

from connections import ROOT, oracle
from oracle_run import base, split_sql


def identity(connection):
    return connection.cursor().execute("""
        SELECT SYS_CONTEXT('USERENV','DB_UNIQUE_NAME'), SYS_CONTEXT('USERENV','CON_NAME'),
               SYS_CONTEXT('USERENV','SESSION_USER') FROM dual
    """).fetchone()


def confirm(cursor, registration_id):
    cursor.callproc('arena.confirm_registration',
                    [56, registration_id, 116, 1000, f'RACE-{registration_id}'])


def run():
    path = ROOT / '.env.oracle-disposable'
    config = dotenv_values(path, interpolate=False) if path.is_file() else {}
    keys = ('ORACLE_USER', 'ORACLE_PASSWORD', 'ORACLE_DSN')
    if config.get('DISPOSABLE_ORACLE') != 'YES' or not all(config.get(k) for k in keys):
        raise SystemExit("Configure the dedicated .env.oracle-disposable as described in ORACLE_FINALIZATION.md")

    def open_target():
        db = connect(user=config[keys[0]], password=config[keys[1]], dsn=config[keys[2]],
                     tcp_connect_timeout=12)
        db.call_timeout = 30000
        return db

    with oracle() as source:
        working = identity(source)
        if config[keys[0]].upper() == working[2].upper():
            raise SystemExit("Use a separate Oracle account with a different schema owner")
    with open_target() as a, open_target() as b:
        target = identity(a)
        if target == working or target != identity(b) or target[2] == working[2]:
            raise SystemExit("Both sessions must target the same disposable owner, separate from the source")
        session_id = "SELECT SYS_CONTEXT('USERENV','SID') FROM dual"
        if a.cursor().execute(session_id).fetchone() == b.cursor().execute(session_id).fetchone():
            raise RuntimeError("Expected distinct Oracle sessions")
        ca = a.cursor()
        counts_sql, = split_sql((base / '06_counts.sql').read_text())
        counts = ca.execute(counts_sql).fetchall()
        if len(counts) != 35 or any(actual != expected for _, actual, expected in counts):
            raise SystemExit("Disposable schema must have the complete clean seed")
        if ca.execute("SELECT status,capacity,entry_fee FROM tournaments WHERE tournament_id=56").fetchone() != ('OPEN',4,1000):
            raise SystemExit("Event 56 is not the expected open four-slot fixture")
        pending = ca.execute("""SELECT registration_id FROM registrations
            WHERE tournament_id=56 AND status='PENDING' ORDER BY registration_id""").fetchall()
        if pending != [(561,), (562,), (563,), (564,), (565,)]:
            raise SystemExit("Expected five pending registrations for event 56")
        for registration_id in (561, 562, 563):
            confirm(ca, registration_id)
        a.commit()
        print("Committed three registrations in the disposable schema.", flush=True)
        confirm(ca, 564)

        cb = b.cursor()
        try:
            cb.execute("SELECT tournament_id FROM tournaments WHERE tournament_id=56 FOR UPDATE NOWAIT")
            raise RuntimeError("Session B acquired the row held by session A")
        except DatabaseError as error:
            if error.args[0].code != 54:
                raise
        b.rollback()
        submitted = Event()

        def compete():
            with b.cursor() as cursor:
                submitted.set()
                try:
                    confirm(cursor, 565)
                except DatabaseError as error:
                    b.rollback()
                    return error.args[0].code, error.args[0].message
                b.rollback()
                raise RuntimeError("Losing confirmation unexpectedly succeeded")

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(compete)
            try:
                if not submitted.wait(5):
                    raise RuntimeError("Session B did not start")
                try:
                    future.result(timeout=2)
                except TimeoutError:
                    print("Session B waited while session A held the event row.", flush=True)
                else:
                    raise RuntimeError("Session B finished before A committed")
                a.commit()
            except BaseException:
                a.rollback()
                raise
            code, message = future.result(timeout=35)
        if code != 20100 or 'Full' not in message:
            raise RuntimeError(f"Expected capacity rejection, received ORA-{code:05d}")
        entries = cb.execute("""SELECT registration_id,status FROM registrations
            WHERE tournament_id=56 ORDER BY registration_id""").fetchall()
        expected = [(i, 'CONFIRMED') for i in (561, 562, 563, 564)] + [(565, 'PENDING')]
        revenue = cb.execute("""SELECT confirmed_count,gross FROM v_tournament_revenue
            WHERE tournament_id=56""").fetchone()
        roster = cb.execute("""SELECT registration_id,COUNT(*) FROM registered_roster
            WHERE tournament_id=56 GROUP BY registration_id ORDER BY registration_id""").fetchall()
        if entries != expected or revenue != (4, 4000) or roster != [(i,5) for i in (561,562,563,564)]:
            raise RuntimeError(f"Unexpected committed outcome {entries}, {revenue}, {roster}")
        print("PASS: 564 committed, 565 rejected as Full, 4/4 places, PKR 4000, 20 roster rows.")


if __name__ == '__main__':
    run()
