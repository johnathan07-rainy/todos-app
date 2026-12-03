---
title: 'Build offline AI features for Notes & Todos'
type: feature
ticket: ''
created: '2026-12-03'
status: built
baseline_revision: '064682e3b9f40f84c43d816d5760378de71a4e13'
route: oneshot
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: []
review_loop_iteration: 0
context:
  - docs/architecture.md
  - docs/backlog.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Notes & Todos currently has no due-date extraction, priority suggestions, automatic tags, or note summaries, limiting how easily users can organize and act on entries.

**Approach:** Implement AI-01 through AI-04 with deterministic local rules that work offline, persist their results through a non-destructive SQLite migration, display them in the existing server-rendered UI, and cover them with pytest tests.

</frozen-after-approval>

## Implementation Notes

Oneshot route selected because the user requested all four features together and explicitly approved keeping the combined scope. Added deterministic local date parsing, priority scoring, bounded topic/keyword tags, and extractive note summaries in `src/smart_features.py`; no external API or new dependency is used. New entries persist ISO due dates, priorities, JSON tags, and summaries. Startup adds missing columns non-destructively and backfills existing rows; priorities refresh when listing so deadline urgency stays current. Updated the entry UI and architecture documentation. The existing uncommitted `.gitignore` change will be preserved and excluded from this feature's commit. Direct review found no actionable defects.

## Verification

**Commands:**
- `./.venv/bin/python -m pytest -q` -- expected: all existing and new tests pass.
