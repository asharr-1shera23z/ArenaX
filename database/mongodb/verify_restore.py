"""Compare a local restore with its source in the same MongoDB instance."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from connections import mongo


def inventory(db):
    return {item["name"]: item["options"] for item in db.list_collections()}


def verify(source, restored):
    if source.name == restored.name:
        raise ValueError("Choose a distinct restore database")
    options = inventory(source)
    if len(options) != 5 or options != inventory(restored):
        raise RuntimeError("Collections or validator options differ")
    for name in sorted(options):
        a, b = source[name], restored[name]
        if a.index_information() != b.index_information():
            raise RuntimeError(f"{name} indexes differ")
        original = list(a.find().sort("_id", 1))
        if original != list(b.find().sort("_id", 1)):
            raise RuntimeError(f"{name} documents differ")
        print(name, len(original), "documents,", len(a.index_information()), "indexes, options match")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restore_database")
    args = parser.parse_args()
    db = mongo()
    with db.client:
        verify(db, db.client[args.restore_database])
