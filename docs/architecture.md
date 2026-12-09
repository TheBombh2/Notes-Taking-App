# Architecture Note — Student Notes & Todos

*Concise summary distilled from [`_bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md`](../_bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md).*

## Technology Choices & Reasons

| Area | Choice | Why |
|---|---|---|
| **Web framework** | **Django 6.1** (server-rendered templates + small vanilla JS enhancements) | Batteries-included ORM, migrations, CSRF protection, forms, and test runner in one monolith (`config/` + `organizer/`) without needing a separate frontend build pipeline. |
| **Database** | **Local SQLite (`db.sqlite3`)** | Zero-config persistent storage for a single-student local app; supports transactions, check/unique constraints, and a 20s busy timeout for concurrent access with the reminder worker. |
| **Classification** | **Deterministic rule-based classifier** (Python + mirrored JS preview) | Instant pre-save suggestion (`Reminder` / `Task` / `Note`) with zero external API calls, zero latency, and predictable behavior. |
| **Reminder delivery** | **Local management command (`send_due_reminders`) + Web Push (VAPID)** | Polls SQLite every 10s under a Windows named mutex (started via Task Scheduler) with bounded retries (3s/6s/12s, 60s cutoff), avoiding external brokers like Redis/Celery. |
| **Bonus AI chatbot** | **Local Ollama (`qwen3:1.7b`)** | Keeps student notes private on-device with no cloud API keys or fees; uses Pydantic DTOs and a server-owned confirmation lifecycle so the LLM never mutates the database directly. |

## Component Diagram

```mermaid
flowchart LR
    Browser[Student Browser<br/>HTML + app.js + Service Worker]
    Views[Django Views & Forms<br/>organizer/views.py, forms.py]
    Queries[Query Layer<br/>organizer/queries.py]
    Services[Domain Services<br/>classification, reminders, dispatch, chat]
    DB[(Local SQLite<br/>db.sqlite3)]
    Worker[Reminder Worker<br/>manage.py send_due_reminders]
    Push[Web Push Service<br/>pywebpush / VAPID]
    Ollama[Local LLM Runtime<br/>Ollama qwen3:1.7b]

    Browser <-->|HTTP + CSRF| Views
    Views --> Queries
    Views --> Services
    Queries --> DB
    Services --> DB
    Services <-->|Local HTTP 127.0.0.1:11434| Ollama
    Worker --> Services
    Services --> Push
    Push -->|Background Notification| Browser
```

## Repository & Application Structure

- **`config/`**: Django project settings (`settings.py`) and root URL routing (`urls.py`).
- **`organizer/`**: Single Django app containing:
  - `models.py`: `Entry` (Note/Task/Reminder), `ReminderSchedule` (1:1 with Reminder), `PushSubscription`, `Tag` (`predefined` / `course` scope), `OrganizerList` (nullable FK on `Entry`, max 1 list per item), `ChatTurn`, and `ChatAction`.
  - `views.py`, `forms.py`, `queries.py`: Request orchestration, validation, and Today/Upcoming, Inbox, Lists, Notifications, and Chat queries.
  - `services/`: `classification.py`, `reminders.py`, `dispatch.py`, `web_push.py`, `chat.py`.
  - `management/commands/`: `send_due_reminders.py` (background worker) and `benchmark_chat.py` (local LLM benchmark).
  - `templates/organizer/` & `static/organizer/`: Server-rendered pages (`today.html`, `inbox.html`, `item_edit.html`, `lists.html`, `list_detail.html`, `notification_settings.html`, `chat.html`), CSS, `app.js`, and `service-worker.js`.
  - `tests/`: 9 Django test modules and 2 Node.js frontend/service-worker test modules.

## Key Design Constraints

- **No login required:** Single-user local prototype running on `127.0.0.1:8000`.
- **Timezone handling:** Browser sends its IANA timezone; timestamps are stored timezone-aware in UTC and grouped in device-local calendar days.
- **Safe fallbacks:** If Web Push prerequisites or Ollama are unavailable, overdue reminders surface as `missed` in-app and all core note/task/list features remain usable.
