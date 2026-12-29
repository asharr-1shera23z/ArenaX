"""Two sessions, one connection owner. No permanent changes."""
from connections import oracle
with oracle() as a, oracle() as b:
    sql="SELECT tournament_id FROM tournaments WHERE tournament_id=56 FOR UPDATE NOWAIT"
    assert a.cursor().execute(sql).fetchone()
    try:
        b.cursor().execute(sql).fetchone()
    except Exception as exc:
        if getattr(exc.args[0],"code",None)!=54: raise
    else: raise AssertionError("Second session obtained occupied lock")
    a.rollback()
    assert b.cursor().execute(sql).fetchone()
    b.rollback()
    print("NOWAIT blocked and rollback released the row")
