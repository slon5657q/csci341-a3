"""connection and sql script helpers"""
import os
from pathlib import Path

from sqlalchemy import create_engine

BASE = Path(__file__).resolve().parent
SCHEMA_FILE = BASE / "db" / "schema.sql"
SEED_FILE = BASE / "db" / "seed.sql"

DEFAULT_URL = "postgresql+psycopg2://postgres:postgres@localhost:5432/conference"


def get_url():
    # render/neon give postgres:// or postgresql://, sqlalchemy wants the driver in it
    url = os.environ.get("DATABASE_URL", DEFAULT_URL)
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg2://" + url[len("postgresql://"):]
    return url


def make_engine():
    # free hosts drop idle connections, pre_ping reconnects
    return create_engine(get_url(), pool_pre_ping=True)


def run_script(conn, path):
    sql = Path(path).read_text(encoding="utf-8")
    conn.exec_driver_sql(sql)


def create_schema(engine):
    with engine.begin() as conn:
        run_script(conn, SCHEMA_FILE)


def insert_seed(engine):
    with engine.begin() as conn:
        run_script(conn, SEED_FILE)


def reset_database(engine):
    create_schema(engine)
    insert_seed(engine)
