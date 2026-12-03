import sqlite3

from src.app import create_app


def test_app_initializes_database_and_loads_saved_entries(tmp_path):
    database_path = tmp_path / "notes-todos.sqlite3"
    config = {"TESTING": True, "DATABASE": str(database_path)}

    first_app = create_app(config)
    with first_app.test_client() as client:
        response = client.post(
            "/entries",
            data={"kind": "note", "content": "Saved between app instances"},
        )
        assert response.status_code == 303

    second_app = create_app(config)
    with second_app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    assert b"Saved between app instances" in response.data

    with sqlite3.connect(database_path) as database:
        tables = database.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'entries'"
        ).fetchall()
    assert tables == [("entries",)]
