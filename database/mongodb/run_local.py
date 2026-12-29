"""Run the mongosh baseline against local arenax_dev and save private evidence."""
import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
from connections import ROOT, mongo, setting

DATABASE = "arenax_dev"
LOCAL = "mongodb://127.0.0.1:27017/"
EXPECTED = {"match_telemetry": 4, "dispute_evidence": 2, "player_activity": 2,
            "tournament_snapshots": 2, "registration_snapshots": 3}


def run(shell, directory, script, suffix=""):
    result = subprocess.run(
        [shell, LOCAL + DATABASE, "--quiet", "--norc", "--file", HERE / (script + ".js")],
        stdout=subprocess.PIPE, check=True, text=True, encoding="utf-8"
    )
    (directory / f"{script}{suffix}.jsonl").write_text(result.stdout, encoding="utf-8")
    return [json.loads(line) for line in result.stdout.splitlines() if line.strip()]


def verify_baseline(db, reports):
    if [r["query"] for r in reports] != [f"Q{i}" for i in range(49, 61)]:
        raise RuntimeError("Missing query output")
    for report in reports:
        if not report["rows"] or report["count"] != len(report["rows"]):
            raise RuntimeError("Empty or incomplete " + report["query"])
        print(report["query"], report["count"], "rows", round(report["elapsedMs"], 3), "ms")

    # Recompute all six aggregates independently from the saved game and case inputs.
    from collections import Counter, defaultdict
    totals = defaultdict(Counter)
    maps, rounds, cases = Counter(), Counter(), Counter()
    for game in db.match_telemetry.find():
        title = game["title"]
        maps[title, game["map"]] += 1
        for player in game["players"]:
            pid = player["player_id"]
            if title == "Valorant":
                for stat in ("kills", "assists", "deaths"):
                    totals[pid][stat] += player[stat]
                totals[pid]["games"] += 1
            elif title == "Tekken 8":
                rounds[pid, player["character"]] += player["rounds_won"]
    for item in db.dispute_evidence.find():
        cases[item["dispute_id"], item["evidence_type"]] += 1
    expected = [
        ((), "kills", {pid: v["kills"] for pid, v in totals.items()}),
        ((), "kd", {pid: v["kills"]/v["deaths"] if v["deaths"] else None for pid, v in totals.items()}),
        ((), "mean", {pid: v["assists"]/v["games"] for pid, v in totals.items()}),
        (("title", "map"), "games", maps),
        (("player", "character"), "rounds", rounds),
        (("dispute", "kind"), "files", cases),
    ]
    for report, (fields, metric, groups) in zip(reports[6:], expected):
        actual = {}
        for row in report["rows"]:
            key = tuple(row["_id"][field] for field in fields) if fields else row["_id"]
            actual[key] = row[metric]
        if actual != groups or len(groups) != report["count"]:
            raise ValueError("Aggregate mismatch in " + report["query"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shell", default="mongosh")
    args = parser.parse_args()
    if setting("MONGODB_URI").rstrip("/") != LOCAL.rstrip("/") or setting("MONGODB_DATABASE") != DATABASE:
        raise SystemExit("Use the local arenax_dev configuration from .env.example")
    db = mongo()
    directory = ROOT / "evidence" / datetime.now(timezone.utc).strftime("mongo-%Y%m%dT%H%M%S%fZ")
    directory.mkdir(parents=True)
    print(directory, flush=True)
    with db.client:
        version = db.client.server_info()["version"]
        shell_version = subprocess.check_output([args.shell, "--version"], text=True).strip()
        print("MongoDB", version, "mongosh", shell_version)
        batches = []
        for suffix in ("", "-retry"):
            setup = run(args.shell, directory, "01_setup", suffix)
            if {item["name"]:len(item["indexes"]) for item in setup} != EXPECTED:
                raise RuntimeError("Check index inventory against the baseline")
            for item in setup:
                if "$jsonSchema" not in item["options"]["validator"]:
                    raise RuntimeError("Missing validator for " + item["name"])
            seed = run(args.shell, directory, "02_seed", suffix)
            if len(seed) != 3 or any(r["inserted"] + r["existing"] != 54 for r in seed):
                raise RuntimeError("Incomplete seed")
            if suffix and any(r["inserted"] for r in seed):
                raise RuntimeError("Seed retry added documents")
            batches.append(seed)
        tests = run(args.shell, directory, "03_tests")
        if {r["collection"] for r in tests if r.get("missingFields") == 121} != set(EXPECTED):
            raise RuntimeError("Missing validator test results")
        stats = [r["plan"]["executionStats"] for r in tests if "plan" in r]
        if len(stats) != 2 or stats[0]["nReturned"] != stats[1]["nReturned"]:
            raise RuntimeError("Inconsistent scan results")
        if "IXSCAN" not in json.dumps(stats[0]) or "COLLSCAN" not in json.dumps(stats[1]):
            raise RuntimeError("Unexpected execution plan")
        counts = {name:db[name].count_documents({}) for name in EXPECTED}
        print("Collection counts", counts)
        reports = run(args.shell, directory, "04_queries")
        verify_baseline(db, reports)
        summary = dict(database=db.name, server=version, shell=shell_version, counts=counts,
                       batches=batches, aggregate_checks=6, status="passed")
        (directory / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("CRUD, validation, seed retry, plans and aggregate checks passed")


if __name__ == "__main__":
    main()
