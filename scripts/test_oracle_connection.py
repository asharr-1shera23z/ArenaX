from connections import oracle
with oracle() as db:
    print(db.cursor().execute("SELECT USER, SYSTIMESTAMP FROM dual").fetchone())
