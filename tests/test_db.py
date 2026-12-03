import json
import sqlite3
from datetime import date

import pytest

from src.app import create_app
from src.db import get_db, init_db
from src.entries import create_entry, list_entries
from src.smart_features import parse_due_date


def test_schema_constraints_and_idempotent_initialization(app):
    with app.app_context():
        create_entry("note", "Keep this entry")
        init_db()

        with pytest.raises(sqlite3.IntegrityError):
            get_db().execute(
                "INSERT INTO entries (kind, content) VALUES (?, ?)",
                ("invalid", "Unsupported kind"),
            )

        with pytest.raises(sqlite3.IntegrityError):
            get_db().execute(
                "INSERT INTO entries (kind, content, completed) VALUES (?, ?, ?)",
                ("note", "Completed note", 1),
            )

        with pytest.raises(sqlite3.IntegrityError):
            get_db().execute(
                "INSERT INTO entries (kind, content) VALUES (?, ?)",
                ("todo", "   "),
            )

        with pytest.raises(sqlite3.IntegrityError):
            get_db().execute(
                "INSERT INTO entries (kind, content, priority) VALUES (?, ?, ?)",
                ("todo", "Invalid priority", "Urgent"),
            )

        entries = get_db().execute("SELECT content FROM entries").fetchall()

    assert [entry["content"] for entry in entries] == ["Keep this entry"]


def test_existing_database_is_migrated_without_losing_or_replacing_entries(tmp_path):
    database_path = tmp_path / "existing.sqlite3"
    with sqlite3.connect(database_path) as database:
        database.execute(
            """
            CREATE TABLE entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL CHECK (kind IN ('note', 'todo')),
                content TEXT NOT NULL CHECK (length(trim(content)) > 0),
                completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                CHECK (kind = 'todo' OR completed = 0)
            )
            """
        )
        database.execute(
            "INSERT INTO entries (kind, content) VALUES (?, ?)",
            (
                "note",
                "The project launch needs a clear budget. "
                "The team will review the timeline next.",
            ),
        )
        database.execute(
            "INSERT INTO entries (kind, content) VALUES (?, ?)",
            ("todo", "Send the invoice by Friday"),
        )

    app = create_app({"TESTING": True, "DATABASE": str(database_path)})
    with app.app_context():
        entries = list_entries()
        init_db()
        migrated_again = list_entries()

    todo = next(entry for entry in entries if entry["kind"] == "todo")
    note = next(entry for entry in entries if entry["kind"] == "note")
    assert todo["content"] == "Send the invoice by Friday"
    assert todo["due_date"] == parse_due_date(
        todo["content"], date.today()
    ).isoformat()
    assert "finance" in todo["tags"]
    assert todo["priority"] in {"High", "Medium", "Low"}
    assert note["content"] == (
        "The project launch needs a clear budget. "
        "The team will review the timeline next."
    )
    assert "project" in note["tags"]
    assert note["summary"]
    assert [entry["id"] for entry in migrated_again] == [
        entry["id"] for entry in entries
    ]
    assert next(
        entry["priority"] for entry in migrated_again if entry["kind"] == "todo"
    ) == todo["priority"]

    with sqlite3.connect(database_path) as database:
        rows = database.execute(
            "SELECT priority, tags FROM entries ORDER BY id"
        ).fetchall()
    assert rows[0][0] is None
    assert rows[1][0] in {"High", "Medium", "Low"}
    assert all(isinstance(json.loads(row[1]), list) for row in rows)
