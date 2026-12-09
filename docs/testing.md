# Test Evidence & Acceptance Checklist

## Automated Test Suite

Automated tests live in `organizer/tests/` (Django standard app layout) and cover models, views, forms, queries, reminder dispatch, Web Push registration, chatbot retrieval/mutations, retrospective remediations, frontend JS, and service-worker behavior.

### Commands & Verified Results (2026-12-09)

```powershell
# Django system check
uv run python manage.py check
# -> System check identified no issues (0 silenced).

# Django test suite (9 modules)
uv run python manage.py test
# -> Ran 141 tests in 1.462s — OK

# Frontend & Service Worker tests (2 Node.js modules)
node --test organizer/tests/app.test.cjs organizer/tests/service_worker.test.cjs
# -> 8 passed, 0 failed (87ms)
```

### Test Modules

| File | Coverage |
|---|---|
| `organizer/tests/test_classification_capture.py` | Quick capture, deterministic Note/Task/Reminder classification, inline override, Inbox visibility |
| `organizer/tests/test_schedules.py` | Local-timezone appointment parsing, 5m–30d lead bounds, one-to-one schedule reconciliation |
| `organizer/tests/test_dispatch.py` | Transactional claiming, retry backoff (3s/6s/12s), 60s deadline, missed & expired-subscription handling |
| `organizer/tests/test_worker.py` | `send_due_reminders` worker polling, `--once` flag, mutex single-instance guard |
| `organizer/tests/test_push_registration.py` | Push subscription registration/disable endpoints, CSRF protection, privacy |
| `organizer/tests/test_organization.py` | Predefined tags, multi-tag OR Inbox filtering, mixed-type lists, single-list FK constraint |
| `organizer/tests/test_chat.py` | Local Ollama adapter, confirmation lifecycle, task/reminder/note/tag/list chat mutations |
| `organizer/tests/test_chat_queries.py` | Database-grounded retrieval, missed-reminder visibility, date/kind filtering |
| `organizer/tests/test_retro_remediations.py` | Regression tests for all retrospective safety & concurrency fixes (candidate PK selection, empty keywords, timezone/error lockout, cancel/confirm races) |
| `organizer/tests/app.test.cjs` | Warm-paper stylesheet check, timezone cookie sync, pre-save type suggestion & manual override |
| `organizer/tests/service_worker.test.cjs` | Push expiry suppression, schedule notification tag reuse, notification click routing |

## Acceptance Checklist

| # | Requirement / Scenario | Result | Evidence |
|---:|---|---|---|
| 1 | App runs locally at `http://127.0.0.1:8000/` without login | **Pass** | Verified via `manage.py check`, `runserver`, and Django tests |
| 2 | Add entries (Note, Task, Reminder) with pre-save type suggestion & override | **Pass** | Automated (`test_classification_capture.py`, `app.test.cjs`) + live UI check |
| 3 | List entries in Inbox (`/inbox/`) and Today/Upcoming (`/`) | **Pass** | Automated + live UI check |
| 4 | Mark tasks as done and persist completion across reloads | **Pass** | Automated + live UI check (`/items/<id>/complete/`) |
| 5 | Data persists in SQLite (`db.sqlite3`) and loads automatically on start | **Pass** | Automated + live restart check |
| 6 | Organize with predefined tags (OR filter) and mixed-type lists (max 1 list/item) | **Pass** | Automated (`test_organization.py`) + live UI check |
| 7 | Reminder scheduling & background Web Push delivery | **Pass (Firefox)** | Firefox Windows 11 background-tab delivery verified; automated dispatch & missed fallback pass |
| 8 | Bonus AI: Local Ollama (`qwen3:1.7b`) chat retrieval & confirmed mutations | **Pass** | Automated (`test_chat.py`, `test_chat_queries.py`) + live Ollama check + 16 GB CPU benchmark (median 2.68s) |
| 9 | Graceful fallback when Ollama or Web Push is unavailable | **Pass** | Automated + live check (core app remains usable; overdue reminders marked `missed`) |

## Known Bugs & Deferred Limitations

1. **Re-enabling a chat-cancelled reminder at the exact same time in Edit UI:** `edit_entry`'s `schedule_unchanged` check (`organizer/views.py`) skips re-arming if the appointment and lead are unchanged after a chat cancellation. *Workaround:* adjust the time or lead by 1 minute and save.
2. **Synchronous chat inference UX:** Chat requests block until local Ollama responds (up to 90s adapter timeout) before redirecting, so an intermediate "pending" message does not appear while waiting.
3. **Deferred external/hardware measurements:** Chrome/Edge Windows 11 push acceptance, 99%/60s long-running push measurement, representative 4–8 GB RAM chatbot benchmark, and a timed ≤5s student usability study are deferred beyond this prototype (tracked in [`_bmad-output/epic-student-notes-todos/deferred-work.md`](../_bmad-output/epic-student-notes-todos/deferred-work.md)).
4. **Cookies disabled on Today (`/`):** If browser cookies are completely blocked, the timezone sync script may attempt repeated reloads on `/`.
