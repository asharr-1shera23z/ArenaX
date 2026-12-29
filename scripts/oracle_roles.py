"""Record owner privileges or prove the two reader roles in a disposable Oracle instance."""
import argparse
import re

from dotenv import dotenv_values
from oracledb import DatabaseError, connect

from connections import ROOT, oracle
from oracle_last_slot import identity


def audit_owner():
    with oracle() as db, db.cursor() as cur:
        cur.execute('SET TRANSACTION READ ONLY')
        privileges = {name for name, in cur.execute('SELECT privilege FROM session_privs')}
        for name in ('CREATE SESSION', 'CREATE TABLE', 'CREATE ROLE', 'CREATE USER', 'GRANT ANY ROLE'):
            print(f"{name} {'available' if name in privileges else 'absent'}")
        grants = cur.execute("""SELECT table_name,grantee,privilege FROM user_tab_privs_made
            WHERE table_name IN ('V_PUBLIC_RESULTS','V_TOURNAMENT_REVENUE','V_PENDING_PAYOUTS')
            ORDER BY table_name,grantee,privilege""").fetchall()
        print(f"Relevant outbound grants: {len(grants)}")
        for grant in grants:
            print(grant)


def verify_readers():
    path = ROOT / '.env.oracle-readers'
    setup = dotenv_values(path, interpolate=False) if path.is_file() else {}
    fields = ('ORACLE_DSN', 'ORACLE_OWNER', 'SPECTATOR_USER', 'SPECTATOR_PASSWORD',
              'FINANCE_USER', 'FINANCE_PASSWORD')
    if not all(setup.get(key) for key in fields):
        raise SystemExit("Configure .env.oracle-readers as described in ORACLE_FINALIZATION.md")
    owner = setup['ORACLE_OWNER'].upper()
    if not re.fullmatch('[A-Z][A-Z0-9_]{0,127}', owner):
        raise SystemExit("Use an unquoted Oracle schema owner")
    if len({owner, setup['SPECTATOR_USER'].upper(), setup['FINANCE_USER'].upper()}) != 3:
        raise SystemExit("Use two distinct readers, separate from the schema owner")
    with oracle() as source:
        if owner == identity(source)[2]:
            raise SystemExit("Use a dedicated disposable schema owner")
    for principal, allowed, denied in (
        ('SPECTATOR', ('v_public_results',), ('v_tournament_revenue', 'payments')),
        ('FINANCE', ('v_tournament_revenue', 'v_pending_payouts'),
         ('v_public_results', 'v_team_history', 'payments')),
    ):
        with connect(user=setup[principal+'_USER'], password=setup[principal+'_PASSWORD'],
                     dsn=setup['ORACLE_DSN'], tcp_connect_timeout=12) as db, db.cursor() as cur:
            cur.execute('SET TRANSACTION READ ONLY')
            enabled = {role for role, in cur.execute('SELECT role FROM session_roles')}
            role = 'AX_' + principal
            if enabled & {'AX_SPECTATOR', 'AX_FINANCE'} != {role}:
                raise RuntimeError("Unexpected role assignment")
            for view in allowed:
                count, = cur.execute(f'SELECT COUNT(*) FROM {owner}.{view}').fetchone()
                if count == 0:
                    raise RuntimeError(f"Expected seeded rows in {view}")
                print(principal, 'allowed', view, count)
            for name in denied:
                try:
                    cur.execute(f'SELECT COUNT(*) FROM {owner}.{name}')
                except DatabaseError as error:
                    if error.args[0].code not in (942, 1031):
                        raise
                    print(principal, 'denied', name, f"ORA-{error.args[0].code:05d}")
                else:
                    raise RuntimeError(f"{principal} unexpectedly read {name}")
    print("PASS: both database roles match their report permissions.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('audit', 'verify-readers'))
    if parser.parse_args().mode == 'audit':
        audit_owner()
    else:
        verify_readers()
