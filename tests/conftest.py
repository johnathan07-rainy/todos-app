import pytest

from src.app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "notes-todos.sqlite3"),
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()
