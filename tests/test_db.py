import sqlite3

import pytest

from src.db import get_db, init_db
from src.entries import create_entry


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

        entries = get_db().execute("SELECT content FROM entries").fetchall()

    assert [entry["content"] for entry in entries] == ["Keep this entry"]
