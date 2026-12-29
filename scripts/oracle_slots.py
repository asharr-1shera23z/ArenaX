"""Upgrade the v1 match-slot keys without rewriting any participant or result."""
import re


def slot_keys(cur):
    rows = cur.execute("""
        SELECT c.constraint_name, c.table_name, c.constraint_type, c.r_constraint_name,
               c.status, c.validated,
               LISTAGG(k.column_name, ',') WITHIN GROUP (ORDER BY k.position)
        FROM user_constraints c JOIN user_cons_columns k
          ON k.constraint_name=c.constraint_name AND k.table_name=c.table_name
        WHERE c.table_name IN ('MATCH_PARTICIPANTS','MATCH_RESULTS')
          AND c.constraint_type IN ('U','R')
        GROUP BY c.constraint_name, c.table_name, c.constraint_type, c.r_constraint_name,
                 c.status, c.validated
    """).fetchall()
    keys = {}
    for name, table, kind, parent, status, validated, columns in rows:
        if (status, validated) != ('ENABLED', 'VALIDATED'):
            raise RuntimeError(f"Inspect disabled or unvalidated constraint {name}")
        keys[name] = (table, kind, columns, parent)
    return keys


def check_virtual_column(cur):
    column = cur.execute("""
        SELECT virtual_column, hidden_column, data_type, data_default
          FROM user_tab_cols
         WHERE table_name='MATCH_PARTICIPANTS' AND column_name='OCCUPIED_MATCH_ID'
    """).fetchone()
    if not column:
        return False
    expression = re.sub(r'[\s"]', '', column[3] or '').upper().replace('ELSENULLEND', 'END')
    if column[:3] != ('YES', 'YES', 'NUMBER') or expression != 'CASEWHENREGISTRATION_IDISNOTNULLTHENMATCH_IDEND':
        raise RuntimeError("Unexpected OCCUPIED_MATCH_ID definition")
    return True


def migrate_slots(cur, schema):
    if not cur.execute("SELECT 1 FROM dual WHERE USER=SYS_CONTEXT('USERENV','CURRENT_SCHEMA')").fetchone():
        raise RuntimeError("Use a dedicated owner session")
    keys = slot_keys(cur)
    legacy = [name for name, key in keys.items()
              if key == ('MATCH_PARTICIPANTS', 'U', 'MATCH_ID,REGISTRATION_ID', None)]
    new_unique = ('MATCH_PARTICIPANTS', 'U', 'REGISTRATION_ID,OCCUPIED_MATCH_ID', None)
    new_winner = ('MATCH_RESULTS', 'R', 'WINNER_REGISTRATION_ID,MATCH_ID', 'UQ_OCCUPIED_SLOT')
    if len(legacy) > 1 or (not legacy and keys.get('FK_WINNER_SLOT') != new_winner):
        raise RuntimeError("Unrecognized match slot schema")
    old_fk = []
    if legacy:
        old_fk = [name for name, key in keys.items()
                  if key == ('MATCH_RESULTS', 'R', 'MATCH_ID,WINNER_REGISTRATION_ID', legacy[0])]
        dependents = cur.execute(
            "SELECT constraint_name FROM user_constraints WHERE r_constraint_name=:parent",
            parent=legacy[0]).fetchall()
        if set(dependents) != {(name,) for name in old_fk} or len(old_fk) > 1:
            raise RuntimeError("Unexpected dependency on the legacy participant key")
        if not old_fk and keys.get('FK_WINNER_SLOT') != new_winner:
            raise RuntimeError("No recognized winner foreign key")

    # Reuse the same definitions as a fresh install. Every DDL step auto-commits.
    definitions = schema.read_text().splitlines()

    def add(table, prefix):
        definition, = [line.strip().rstrip(',') for line in definitions
                       if line.strip().startswith(prefix)]
        print(f"Adding {prefix} to {table}", flush=True)
        cur.execute(f"ALTER TABLE {table} ADD ({definition})")

    if not check_virtual_column(cur):
        add('match_participants', 'occupied_match_id ')
        if not check_virtual_column(cur):
            raise RuntimeError("Virtual column missing")
    if 'UQ_OCCUPIED_SLOT' not in keys:
        add('match_participants', 'CONSTRAINT uq_occupied_slot ')
    if slot_keys(cur).get('UQ_OCCUPIED_SLOT') != new_unique:
        raise RuntimeError("Unexpected occupied slot key")
    if 'FK_WINNER_SLOT' not in keys:
        add('match_results', 'CONSTRAINT fk_winner_slot ')
    if slot_keys(cur).get('FK_WINNER_SLOT') != new_winner:
        raise RuntimeError("New winner foreign key failed verification")

    # Only retire the two exact v1 constraints after the new FK is enabled and validated.
    for table, names in [('match_results', old_fk), ('match_participants', legacy)]:
        for name in names:
            quoted = name.replace('"', '""')
            cur.execute(f'ALTER TABLE {table} DROP CONSTRAINT "{quoted}"')
    final = slot_keys(cur)
    if final.get('FK_WINNER_SLOT') != new_winner or any(name in final for name in old_fk + legacy):
        raise RuntimeError("Incomplete slot migration")
    print("Occupied slot key and winner foreign key enabled and validated.")
    body_status = """SELECT status FROM user_objects
                     WHERE object_type='PACKAGE BODY' AND object_name='ARENA'"""
    if cur.execute(body_status).fetchone() == ('INVALID',):
        cur.execute("ALTER PACKAGE arena COMPILE BODY REUSE SETTINGS")
        if cur.execute(body_status).fetchone() != ('VALID',):
            errors = cur.execute("""SELECT line,text FROM user_errors
                                    WHERE name='ARENA' AND type='PACKAGE BODY'""").fetchall()
            raise RuntimeError(f"ARENA body compilation failed: {errors}")
        print("Recompiled and verified the ARENA package body.")
