import json
from datetime import date

from .db import get_db
from .smart_features import (
    generate_tags,
    parse_due_date,
    suggest_priority,
    summarize_note,
)


def create_entry(kind, content):
    if kind not in {"note", "todo"}:
        raise ValueError("Choose either a note or a todo.")

    content = content.strip()
    if not content:
        raise ValueError("Content cannot be blank.")

    due_date = parse_due_date(content) if kind == "todo" else None
    priority = suggest_priority(content, due_date) if kind == "todo" else None
    tags = json.dumps(generate_tags(content), ensure_ascii=False)
    summary = summarize_note(content) if kind == "note" else None
    database = get_db()
    cursor = database.execute(
        "INSERT INTO entries (kind, content, due_date, priority, tags, summary) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            kind,
            content,
            due_date.isoformat() if due_date is not None else None,
            priority,
            tags,
            summary,
        ),
    )
    database.commit()
    return cursor.lastrowid


def list_entries():
    rows = get_db().execute(
        "SELECT id, kind, content, completed, created_at, due_date, priority, "
        "tags, summary "
        "FROM entries ORDER BY created_at DESC, id DESC"
    ).fetchall()
    today = date.today()
    entries = []
    database = get_db()
    priorities_changed = False
    for row in rows:
        entry = dict(row)
        entry["tags"] = json.loads(entry["tags"])
        priority = (
            suggest_priority(
                entry["content"],
                entry["due_date"],
                today,
                completed=bool(entry["completed"]),
            )
            if entry["kind"] == "todo"
            else None
        )
        if entry["priority"] != priority:
            database.execute(
                "UPDATE entries SET priority = ? WHERE id = ?",
                (priority, entry["id"]),
            )
            priorities_changed = True
        entry["priority"] = priority
        entries.append(entry)
    if priorities_changed:
        database.commit()
    return entries


def complete_todo(entry_id):
    cursor = get_db().execute(
        "UPDATE entries SET completed = 1, priority = 'Low' "
        "WHERE id = ? AND kind = 'todo'",
        (entry_id,),
    )
    get_db().commit()
    return cursor.rowcount == 1
