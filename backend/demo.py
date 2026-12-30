"""Create a separate demo identity with a password entered privately at the terminal."""

import argparse
from getpass import getpass

from scripts.connections import oracle

from .auth import hasher
from .db import next_id

ACCOUNTS = {
    "player": "PLAYER",
    "captain": "PLAYER",
    "organiser": "ORGANISER",
    "referee-a": "REFEREE",
    "referee-b": "REFEREE",
    "reviewer": "REFEREE",
    "sponsor": "SPONSOR",
    "admin": "ADMIN",
}


def provision(label):
    email = f"{label}@demo.arenax.invalid"
    password = getpass("Choose a private password (12–128 characters): ")
    if not 12 <= len(password) <= 128 or password != getpass("Confirm password: "):
        raise SystemExit("Password length or confirmation is invalid")
    with oracle() as conn, conn.cursor() as cur:
        if cur.execute("select 1 from users where email=:e", e=email).fetchone():
            raise SystemExit("This demo identity already exists")
        uid = next_id(cur)
        role = ACCOUNTS[label]
        cur.execute(
            "insert into users(user_id,email,password_hash,display_name) values(:u,:e,:h,:n)",
            u=uid,
            e=email,
            h=hasher.hash(password),
            n="Demo " + label,
        )
        cur.execute(
            "insert into user_roles select :u,role_id from roles where role_name=:n",
            u=uid,
            n=role,
        )
        if role == "PLAYER":
            cur.execute(
                "insert into players(player_id,gamer_tag) values(:u,:t)",
                u=uid,
                t=f"demo_{label}_{uid}",
            )
            cur.execute(
                "insert into competitors(competitor_id,player_id) values(ax_id.nextval,:u)",
                u=uid,
            )
        elif role == "ORGANISER":
            cur.execute("insert into organisers values(:u,'ArenaX Demo')", u=uid)
        elif role == "REFEREE":
            cur.execute("insert into referees values(:u,'Demo official')", u=uid)
        elif role == "SPONSOR":
            sid = next_id(cur)
            cur.execute("insert into sponsors values(:s,'ArenaX Demo Sponsor')", s=sid)
            cur.execute("insert into sponsor_users values(:s,:u)", s=sid, u=uid)
        conn.commit()
    print(f"Created {role} account {email}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("account", choices=ACCOUNTS)
    provision(parser.parse_args().account)
