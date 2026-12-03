import json
import sqlite3
from pathlib import Path

from flask import current_app, g

from .smart_features import (
    generate_tags,
    parse_due_date,
    suggest_priority,
    summarize_note,
)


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
        database = get_db()
        database.executescript(schema_file.read())

    columns = {
        row["name"] for row in database.execute("PRAGMA table_info(entries)")
    }
    migrations = (
        ("due_date", "TEXT"),
        ("priority", "TEXT"),
        ("tags", "TEXT NOT NULL DEFAULT '[]'"),
        ("summary", "TEXT"),
    )
    for column, definition in migrations:
        if column not in columns:
            database.execute(
                f"ALTER TABLE entries ADD COLUMN {column} {definition}"
            )

    _backfill_entry_features(database)
    database.commit()


def _backfill_entry_features(database):
    rows = database.execute(
        "SELECT id, kind, content, completed, due_date, priority, tags, summary "
        "FROM entries"
    ).fetchall()
    for row in rows:
        due_date = row["due_date"]
        if row["kind"] == "todo" and due_date is None:
            parsed_date = parse_due_date(row["content"])
            if parsed_date is not None:
                due_date = parsed_date.isoformat()

        priority = (
            suggest_priority(
                row["content"],
                due_date,
                completed=bool(row["completed"]),
            )
            if row["kind"] == "todo"
            else None
        )
        tags = row["tags"] or "[]"
        if tags == "[]":
            tags = json.dumps(generate_tags(row["content"]), ensure_ascii=False)

        summary = row["summary"]
        if row["kind"] == "note" and summary is None:
            summary = summarize_note(row["content"])

        if (
            due_date != row["due_date"]
            or priority != row["priority"]
            or tags != row["tags"]
            or summary != row["summary"]
        ):
            database.execute(
                "UPDATE entries SET due_date = ?, priority = ?, tags = ?, "
                "summary = ? WHERE id = ?",
                (due_date, priority, tags, summary, row["id"]),
            )
