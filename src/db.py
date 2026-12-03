import sqlite3
from pathlib import Path

from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_error=None):
    database = g.pop("db", None)
    if database is not None:
        database.close()


def init_db():
    schema_path = Path(__file__).with_name("schema.sql")
    with schema_path.open(encoding="utf-8") as schema_file:
        get_db().executescript(schema_file.read())
