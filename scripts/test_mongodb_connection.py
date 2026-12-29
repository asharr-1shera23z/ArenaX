from connections import mongo
db=mongo()
with db.client:
    print(db.name,db.command("ping"))
