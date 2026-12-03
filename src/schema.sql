CREATE TABLE IF NOT EXISTS entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL CHECK (kind IN ('note', 'todo')),
    content TEXT NOT NULL CHECK (length(trim(content)) > 0),
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    due_date TEXT,
    priority TEXT CHECK (priority IN ('High', 'Medium', 'Low') OR priority IS NULL),
    tags TEXT NOT NULL DEFAULT '[]',
    summary TEXT,
    CHECK (kind = 'todo' OR completed = 0),
    CHECK (kind = 'todo' OR priority IS NULL)
);
