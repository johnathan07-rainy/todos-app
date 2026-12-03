---
title: 'Build the core Notes & Todos MVP'
type: feature
ticket: ''
created: '2026-12-03'
status: in-progress
baseline_revision: 'b15238765748e2aa79a32cdf22c64bb00d2113d7'
route: oneshot
route_source: pinned
risk: medium
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - docs/architecture.md
  - docs/backlog.md
  - docs/decisions.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The repository has no working Notes & Todos web app, so users cannot capture, review, or track their entries.

**Approach:** Implement MVP-01 through MVP-05 as a server-rendered Flask app with SQLite persistence, automatic startup initialization, and pytest coverage, following the provided architecture and backlog.

</frozen-after-approval>

## Implementation Notes

Implemented the Flask app factory, request-scoped SQLite connection, idempotent schema initialization, parameterized entry operations, server-rendered add/list/complete routes, and minimal styling. Added isolated app/DB/repository/route tests and ignored the runtime `instance/` database directory. Schema loading is relative to the Python package so app initialization does not depend on the launch directory. Validation runs with the project virtual environment because `python` is not available on PATH.

## Verification

**Commands:**
- `./.venv/bin/python -m pytest -q` -- expected: all unit and route tests pass.
