import os

from flask import Flask

from .db import close_db, init_db
from .routes import entries_bp


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        DATABASE=os.path.join(app.instance_path, "notes-todos.sqlite3"),
    )

    if test_config is not None:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)
    database_path = app.config["DATABASE"]
    if database_path != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(database_path)), exist_ok=True)

    app.teardown_appcontext(close_db)
    app.register_blueprint(entries_bp)

    with app.app_context():
        init_db()

    return app
