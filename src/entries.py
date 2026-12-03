from .db import get_db


def create_entry(kind, content):
    if kind not in {"note", "todo"}:
        raise ValueError("Choose either a note or a todo.")

    content = content.strip()
    if not content:
        raise ValueError("Content cannot be blank.")

    database = get_db()
    cursor = database.execute(
        "INSERT INTO entries (kind, content) VALUES (?, ?)",
        (kind, content),
    )
    database.commit()
    return cursor.lastrowid


def list_entries():
    return get_db().execute(
        "SELECT id, kind, content, completed, created_at "
        "FROM entries ORDER BY created_at DESC, id DESC"
    ).fetchall()


def complete_todo(entry_id):
    cursor = get_db().execute(
        "UPDATE entries SET completed = 1 WHERE id = ? AND kind = 'todo'",
        (entry_id,),
    )
    get_db().commit()
    return cursor.rowcount == 1
