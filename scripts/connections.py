from pathlib import Path
import os
from dotenv import load_dotenv
import oracledb
from pymongo import MongoClient

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env', interpolate=False)

def setting(key):
    if not os.getenv(key):
        raise SystemExit(f"Missing {key} in private .env")
    return os.environ[key]

def oracle():
    return oracledb.connect(user=setting("ORACLE_USER"), password=setting("ORACLE_PASSWORD"),
                            dsn=setting("ORACLE_DSN"), tcp_connect_timeout=12)

def mongo():
    name=setting("MONGODB_DATABASE")
    if name in {"admin","local","config","test"}:
        raise SystemExit("Choose a dedicated ArenaX database")
    return MongoClient(setting("MONGODB_URI"),serverSelectionTimeoutMS=5000)[name]
