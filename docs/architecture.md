---
title: Notes & Todos Web App Architecture
status: final
created: 2026-12-03
updated: 2026-12-03
sources:
  - backlog.md
  - decisions.md
  - https://flask.palletsprojects.com/en/stable/patterns/appfactories/
  - https://flask.palletsprojects.com/en/stable/tutorial/database/
---

# Notes & Todos Web App Architecture

## Purpose and scope

This document defines the implementation contract for the Python Notes & Todos web app: a small Flask application, server-rendered pages, and persistent SQLite storage. It maps the backlog into increments that can be implemented and tested independently.

The MVP supports creating and listing notes and todos, marking todos done, initializing the database safely, and showing saved entries when the app is opened after a restart. AI due-date parsing, tagging, summarization, and priority suggestions are later work and are not part of the MVP schema or routes.

`docs/backlog.md` is the product scope. `docs/decisions.md` contains no recorded decisions; Flask + server-rendered HTML was confirmed for this design.

## Architecture decisions

| Area | Decision | Rationale |
|---|---|---|
| Web framework | Flask with Jinja-rendered HTML | One small Python app serves both forms and pages; no separate frontend build is needed. |
| Database | SQLite through Python's `sqlite3` standard library | Persistent local storage without a separate database service or ORM. |
| Database access | One SQLite connection per Flask application context, stored on `g` and closed at teardown | Reuses the connection within a request while keeping request data isolated. |
| App construction | `create_app(test_config=None)` factory | Allows tests to create isolated app instances with temporary database files. |
| Deployment assumption | [ASSUMPTION: single-user app on a trusted local machine; authentication and internet-facing deployment are out of MVP scope.] | The backlog has no accounts, sharing, or multi-user requirements. |
| Python baseline | [ASSUMPTION: Python 3.11 or newer.] | Provides a current, broadly supported baseline for a new small app. |

Flask's official documentation describes the app-factory pattern for configurable and testable instances, and request-scoped SQLite connections using `g`. The implementation should follow those patterns without adding an ORM or a database server.

## Runtime flow

```mermaid
flowchart LR
    Browser --> Routes[Flask routes]
    Routes --> Entries[Entry operations]
    Entries --> DB[SQLite connection]
    DB --> File[(instance/notes-todos.sqlite3)]
    Routes --> Templates[Jinja templates]
    Templates --> Browser
```

The database is the source of truth. App creation initializes the schema idempotently; `GET /` queries SQLite and renders the current saved entries. Do not copy all entries into an app-level in-memory cache: reading on the page request ensures new app instances and page reloads see persisted data.

## Project structure

```text
src/
├── __init__.py
├── app.py
├── db.py
├── entries.py
├── routes.py
├── schema.sql
├── static/
│   └── style.css
└── templates/
    └── index.html

tests/
├── __init__.py
├── conftest.py
├── test_app.py
├── test_db.py
├── test_entries.py
└── test_routes.py

requirements.txt
instance/                     # created at runtime; not committed
└── notes-todos.sqlite3
```

Add `/instance/` to `.gitignore` when implementing the scaffold so the runtime database is not committed. The current `.gitignore` does not exclude this directory.

| File | Responsibility |
|---|---|
| `src/__init__.py` | Makes `src` importable as a package. |
| `src/app.py` | Defines `create_app(test_config=None)`, sets defaults, creates the instance directory, registers database teardown and routes, and initializes the schema. |
| `src/db.py` | Opens/reuses the SQLite connection on Flask `g`, closes it at app-context teardown, and runs idempotent schema initialization. |
| `src/schema.sql` | Creates the MVP `entries` table with constraints; must not drop existing data. |
| `src/entries.py` | Parameterized SQL operations for creating, listing, and completing entries; validates entry-specific rules. |
| `src/routes.py` | Defines the web blueprint, request validation, response codes, and template rendering. |
| `src/templates/index.html` | Renders the add-entry form, errors, and notes/todos list. Use Jinja autoescaping. |
| `src/static/style.css` | Minimal page styling; no JavaScript framework or frontend build pipeline. |
| `tests/conftest.py` | Creates a test app using `tmp_path` for an isolated database and provides a Flask test client. |
| `tests/test_app.py` | Verifies app creation, automatic database initialization, and saved-entry loading across app instances. |
| `tests/test_db.py` | Verifies schema shape, constraints, and idempotent initialization. |
| `tests/test_entries.py` | Verifies entry creation, deterministic listing, completion rules, and persistence operations. |
| `tests/test_routes.py` | Verifies form endpoints, validation, redirects, rendered entries, and not-found behavior. |

## Dependencies and commands

`requirements.txt`:

```text
Flask>=3.1,<4.0
pytest>=8.3,<10.0
```

`sqlite3`, Jinja, and Werkzeug are provided by Python or Flask; do not add separate dependencies for them. `pytest` is included for the requested unit tests.

From the repository root:

```bash
python -m pip install -r requirements.txt
flask --app src.app run --debug
python -m pytest -q
```

The Flask development server is for local development, not public production hosting.

## SQLite contract

Default database path: `instance/notes-todos.sqlite3`, overridable through `app.config["DATABASE"]` so tests can use a temporary file.

`src/schema.sql` defines:

```sql
CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('note', 'todo')),
    content TEXT NOT NULL CHECK (length(trim(content)) > 0),
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (kind = 'todo' OR completed = 0)
);
```

Contract details:

- `kind` distinguishes notes from todos; only todos may be completed.
- `content` is required and whitespace-only content is invalid. The route trims submitted content before storage.
- `completed` is stored as SQLite integer `0` or `1`; notes always remain `0`.
- `created_at` is SQLite UTC time in its default text format.
- List order is newest first, with `id DESC` as a stable tie-breaker.
- All user-provided SQL values use bound parameters (`?` placeholders).
- Startup uses `CREATE TABLE IF NOT EXISTS`; it never drops or resets user data.
- Due dates, tags, summaries, and priority fields are intentionally absent until their AI backlog stories are implemented. Add schema changes with a non-destructive migration when those features are picked up.

## Web routes

The MVP is a server-rendered HTML app, not a JSON API. Successful form submissions use Post/Redirect/Get with HTTP `303 See Other`.

| Method and path | Request | Success | Errors and behavior |
|---|---|---|---|
| `GET /` | None | `200`; renders the add form and all entries, newest first. The route queries SQLite on every request, loading saved entries on startup/reload. | Database errors are not converted into an empty list; allow them to surface as application errors. |
| `POST /entries` | Form fields `kind` (`note` or `todo`) and `content` | Creates an entry with `completed = 0`, then returns `303` to `/`. | Invalid kind, missing content, or blank content returns `400` and re-renders the form with an error. |
| `POST /entries/<int:entry_id>/complete` | No body | Sets an existing todo to done and returns `303` to `/`. Repeating the request is safe (idempotent). | Returns `404` when the ID does not exist or refers to a note. |

Do not add edit, delete, account, API, or AI endpoints as part of these MVP stories; none are required by the backlog.

## Incremental implementation and tests

Product priority in the backlog is not the same as technical dependency order. Build the shared persistence foundation before the entry workflows that depend on it.

| Increment | Backlog coverage | Implement | Minimum tests / acceptance |
|---|---|---|---|
| 1. Scaffold and dependencies | Foundation for all stories | Create the listed package/test layout, app factory, `requirements.txt`, and ignore runtime `instance/`. | Install requirements; importing and constructing the app succeeds; pytest discovers tests. |
| 2. Database initialization | MVP-03 Persistent SQLite storage | Add `schema.sql`, connection lifecycle, and startup initialization. | New app creates the database and `entries` table; initializing twice preserves existing rows; SQLite constraints reject invalid kinds and completed notes. |
| 3. Add and list entries | MVP-01 Add entry; MVP-02 List entries | Implement repository operations, `GET /`, `POST /entries`, and the index template. | Valid note/todo submissions persist and redirect; blank/invalid submissions return `400`; list contains saved entries in deterministic newest-first order. |
| 4. Load saved entries | MVP-04 Auto-load saved entries on startup | Initialize schema in `create_app`; load from SQLite in `GET /` with no in-memory cache. | Create an entry, construct a new app using the same database file, then verify `GET /` renders that entry. A fresh database renders an empty list. |
| 5. Complete todos | MVP-05 Mark todo as done | Implement completion operation and its form/action on todo rows. | Completing a todo persists `completed = 1`; repeat completion succeeds; a note ID and a missing ID return `404`. |
| 6. AI enhancements | AI-01 through AI-04 (later) | Add only when those stories are prioritized; decide their persistence changes with each feature. | Keep AI dependencies, schema, and endpoints out of MVP tests until implementation. |

## References

- [Flask application factories](https://flask.palletsprojects.com/en/stable/patterns/appfactories/)
- [Flask tutorial: define and access the database](https://flask.palletsprojects.com/en/stable/tutorial/database/)
- [Product backlog](./backlog.md)
- [Project decisions](./decisions.md)
