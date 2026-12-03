from datetime import date

import pytest

from src.db import get_db
from src.entries import complete_todo, create_entry, list_entries


def test_create_and_list_entries_in_newest_first_order(app):
    with app.app_context():
        older_id = create_entry("note", "Older note")
        newer_id = create_entry("todo", "Newer todo")
        entries = list_entries()

    assert [entry["id"] for entry in entries] == [newer_id, older_id]
    assert [entry["content"] for entry in entries] == ["Newer todo", "Older note"]
    assert entries[0]["completed"] == 0
    assert entries[0]["priority"] == "Low"
    assert entries[1]["priority"] is None


@pytest.mark.parametrize(
    ("kind", "content"),
    [("other", "Not supported"), ("note", "   "), ("todo", "\n\t")],
)
def test_create_entry_rejects_invalid_kind_or_blank_content(app, kind, content):
    with app.app_context(), pytest.raises(ValueError):
        create_entry(kind, content)


def test_complete_todo_is_idempotent_and_does_not_complete_notes(app):
    with app.app_context():
        todo_id = create_entry("todo", "Finish this")
        note_id = create_entry("note", "Keep this")

        assert complete_todo(todo_id) is True
        assert complete_todo(todo_id) is True
        assert complete_todo(note_id) is False
        assert complete_todo(9999) is False

        entries = {entry["id"]: entry for entry in list_entries()}

    assert entries[todo_id]["completed"] == 1
    assert entries[todo_id]["priority"] == "Low"
    assert entries[note_id]["completed"] == 0
    assert entries[note_id]["priority"] is None


def test_list_refreshes_and_persists_priority_as_deadline_approaches(
    app, monkeypatch
):
    class FrozenDate:
        @staticmethod
        def today():
            return date(2026, 12, 3)

    with app.app_context():
        todo_id = create_entry("todo", "Review the project plan")
        get_db().execute(
            "UPDATE entries SET due_date = ?, priority = ? WHERE id = ?",
            ("2026-12-10", "Low", todo_id),
        )
        get_db().commit()
        monkeypatch.setattr("src.entries.date", FrozenDate)

        assert list_entries()[0]["priority"] == "Medium"
        assert get_db().execute(
            "SELECT priority FROM entries WHERE id = ?", (todo_id,)
        ).fetchone()["priority"] == "Medium"

        class NextDay:
            @staticmethod
            def today():
                return date(2026, 12, 9)

        monkeypatch.setattr("src.entries.date", NextDay)
        assert list_entries()[0]["priority"] == "High"
        assert get_db().execute(
            "SELECT priority FROM entries WHERE id = ?", (todo_id,)
        ).fetchone()["priority"] == "High"
