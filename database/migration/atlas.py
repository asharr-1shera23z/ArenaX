"""Copy the verified ArenaX BSON documents and metadata to an empty Atlas database."""

import argparse
import json
import os
from datetime import UTC, datetime

from bson import BSON
from dotenv import dotenv_values
from pymongo import IndexModel, MongoClient
from pymongo.errors import PyMongoError

from backend.cloud_config import atlas_identity, validate_atlas_runtime
from database.migration import migrate
from scripts.connections import ROOT, oracle

NAME = "arenax_dev"
LOCAL = "mongodb://127.0.0.1:27017"
COUNTS = {
    "match_telemetry": (54, 4),
    "dispute_evidence": (54, 2),
    "player_activity": (54, 2),
    "tournament_snapshots": (56, 2),
    "registration_snapshots": (229, 3),
}


def capture(db):
    collection_info = {item["name"]: item for item in db.list_collections()}
    if set(collection_info) != set(COUNTS):
        raise ValueError(
            "Collection inventory differs from the five ArenaX collections"
        )
    result = {}
    for name, (expected_count, expected_indexes) in COUNTS.items():
        info = collection_info[name]
        options = info["options"]
        if info["type"] != "collection" or "$jsonSchema" not in options.get(
            "validator", {}
        ):
            raise ValueError(f"{name} has no expected JSON Schema validator")
        indexes = {
            key: {k: v for k, v in index.items() if k not in ("v", "ns")}
            for key, index in db[name].index_information().items()
        }
        documents = list(db[name].find().sort("_id", 1))
        if (len(documents), len(indexes)) != (expected_count, expected_indexes):
            raise ValueError(f"{name} counts differ from the verified baseline")
        result[name] = {"options": options, "indexes": indexes, "documents": documents}
    return result


def verify_copy(expected, actual):
    for name, collection in expected.items():
        other = actual[name]
        if (collection["options"], collection["indexes"]) != (
            other["options"],
            other["indexes"],
        ):
            raise ValueError(f"{name} validator options or index definitions differ")
        if [BSON.encode(d) for d in collection["documents"]] != [
            BSON.encode(d) for d in other["documents"]
        ]:
            raise ValueError(f"{name} BSON documents differ")


def write_empty_target(snapshot, target):
    if target.list_collection_names():
        raise ValueError(
            "Destination already has collections. Use verify to inspect it"
        )
    for name, source in snapshot.items():
        collection = target.create_collection(name, **source["options"])
        indexes = [
            IndexModel(
                index["key"], name=key, **{k: v for k, v in index.items() if k != "key"}
            )
            for key, index in source["indexes"].items()
            if key != "_id_"
        ]
        if indexes:
            collection.create_indexes(indexes)
        collection.insert_many(source["documents"], ordered=True)


def parity(db, version):
    with oracle() as conn, conn.cursor() as cursor:
        return migrate.sync(
            cursor, db, False, version, baseline=True, emit=lambda *_: None
        )


def load_atlas():
    private = dotenv_values(ROOT / ".env.atlas", interpolate=False)
    admin_uri = os.getenv("ATLAS_MIGRATION_URI") or private.get("ATLAS_MIGRATION_URI")
    runtime_uri = os.getenv("ATLAS_RUNTIME_URI") or private.get("ATLAS_RUNTIME_URI")
    if not admin_uri or not runtime_uri:
        raise ValueError("Configure both private Atlas URIs in .env.atlas")
    admin_host, admin_user = atlas_identity(admin_uri)
    runtime_host, runtime_user = atlas_identity(runtime_uri)
    if (
        admin_host != runtime_host
        or admin_user == runtime_user
        or runtime_user != "arenax_app"
    ):
        raise ValueError(
            "Use distinct migration and arenax_app users on the same Atlas cluster"
        )
    return admin_uri, runtime_uri


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["local-check", "migrate", "verify"])
    args = parser.parse_args()
    local_uri = dotenv_values(ROOT / ".env", interpolate=False).get("MONGODB_URI", "")
    if local_uri.rstrip("/") != LOCAL:
        raise ValueError(
            "The private .env source must use the verified localhost MongoDB"
        )
    with MongoClient(LOCAL, serverSelectionTimeoutMS=5000) as source:
        snapshot = capture(source[NAME])
        initial = parity(source[NAME], None)
        print(
            "Local source verified: five collections, 447 documents, five validators, 13 indexes and three Oracle comparisons.",
            flush=True,
        )
        if args.mode == "local-check":
            return
        admin_uri, runtime_uri = load_atlas()
        options = {"tls": True, "serverSelectionTimeoutMS": 12000, "timeoutMS": 20000}
        with (
            MongoClient(admin_uri, **options) as migration_client,
            MongoClient(runtime_uri, **options) as restricted,
        ):
            dest = migration_client[NAME]
            validate_atlas_runtime(restricted[NAME])
            if args.mode == "migrate":
                write_empty_target(snapshot, dest)
            verify_copy(snapshot, capture(restricted[NAME]))
            verify_copy(snapshot, capture(source[NAME]))
            result = parity(restricted[NAME], initial["version"])
    summary = {
        "completed_utc": datetime.now(UTC).isoformat(),
        "version": result["version"],
        "collections": {
            name: {"documents": count, "indexes": indexes, "validator_equal": True}
            for name, (count, indexes) in COUNTS.items()
        },
        "comparisons": [
            {
                "label": item["label"],
                "rows": len(item["oracle"]),
                "match": item["match"],
            }
            for item in result["comparisons"]
        ],
    }
    evidence = (
        ROOT / "evidence" / datetime.now(UTC).strftime("atlas-%Y%m%dT%H%M%S%fZ.json")
    )
    evidence.parent.mkdir(exist_ok=True)
    evidence.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("Atlas documents, validators, indexes and Oracle parity verified.")
    print(
        "Copy ARENAX_SNAPSHOT_VERSION from the version field in the private evidence:",
        evidence.name,
    )


if __name__ == "__main__":
    try:
        main()
    except ValueError as exc:
        # Input or baseline errors authored here never include connection strings.
        if (
            exc.args
            and type(exc) is ValueError
            and all(
                token not in str(exc).lower()
                for token in ("mongodb://", "mongodb+srv://", "password")
            )
        ):
            raise SystemExit(str(exc)) from None
        raise SystemExit(
            "Invalid source, destination, or connection configuration."
        ) from None
    except PyMongoError as exc:
        raise SystemExit(
            f"MongoDB operation failed ({type(exc).__name__}). Check access list and roles. If copy began, verify destination before retrying."
        ) from None
    except Exception as exc:
        raise SystemExit(
            f"Migration verification failed ({type(exc).__name__}). Review private configuration and source availability."
        ) from None
