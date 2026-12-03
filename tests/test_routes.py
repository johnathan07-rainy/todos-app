import pytest

from src.entries import create_entry


def test_home_renders_empty_state_and_add_form(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"No entries yet." in response.data
    assert b'name="kind"' in response.data
    assert b'name="content"' in response.data


@pytest.mark.parametrize(
    ("data", "error"),
    [
        ({"kind": "invalid", "content": "Text"}, b"Choose either a note or a todo."),
        ({"kind": "note", "content": "   "}, b"Content cannot be blank."),
        ({"kind": "todo"}, b"Content cannot be blank."),
        ({"content": "Text"}, b"Choose either a note or a todo."),
    ],
)
def test_invalid_entry_submission_renders_error_with_bad_request(client, data, error):
    response = client.post("/entries", data=data)

    assert response.status_code == 400
    assert error in response.data


@pytest.mark.parametrize("kind", ["note", "todo"])
def test_add_entry_redirects_and_renders_saved_entry(client, kind):
    response = client.post(
        "/entries",
        data={"kind": kind, "content": "  A useful entry  "},
    )

    assert response.status_code == 303
    assert response.headers["Location"] == "/"

    listing = client.get("/")
    assert b"A useful entry" in listing.data
    assert b"  A useful entry  " not in listing.data


def test_entry_content_is_html_escaped(client):
    client.post(
        "/entries",
        data={"kind": "note", "content": "<script>alert(1)</script>"},
    )

    response = client.get("/")

    assert b"&lt;script&gt;" in response.data
    assert b"<script>" not in response.data


def test_ai_features_are_visible_on_saved_entries(client):
    client.post(
        "/entries",
        data={
            "kind": "todo",
            "content": "Urgent dentist appointment tomorrow",
        },
    )
    client.post(
        "/entries",
        data={
            "kind": "note",
            "content": (
                "The project launch needs a clear budget. "
                "The team will review the timeline next."
            ),
        },
    )

    response = client.get("/")

    assert b"Due " in response.data
    assert b"Priority:" in response.data
    assert b"High" in response.data
    assert b"health" in response.data
    assert b"Summary" in response.data
    assert b"project" in response.data


def test_complete_todo_redirects_and_is_repeatable(client):
    with client.application.app_context():
        todo_id = create_entry("todo", "Complete me")

    first = client.post(f"/entries/{todo_id}/complete")
    second = client.post(f"/entries/{todo_id}/complete")
    listing = client.get("/")

    assert first.status_code == 303
    assert second.status_code == 303
    assert b"Done" in listing.data
    assert b"Mark done" not in listing.data


def test_complete_note_or_missing_entry_returns_not_found(client):
    with client.application.app_context():
        note_id = create_entry("note", "Not a todo")

    assert client.post(f"/entries/{note_id}/complete").status_code == 404
    assert client.post("/entries/9999/complete").status_code == 404
