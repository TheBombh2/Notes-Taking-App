# Product Backlog — Student Notes & Todos

> **Note for team review:** User Value (1–5) and Story Points (Fibonacci: 1, 2, 3, 5, 8, 13) below are proposed from the BMAD story risk/scope records in `_bmad-output/epic-student-notes-todos/tickets/tickets.toml`. Please confirm or adjust them as a team before submission.

## Ranked Backlog & Final Status

| Rank | ID | Feature / Story | Value (1–5) | Story Points | Scope | Final Status | Why / Evidence |
|---:|---|---|---:|---:|---|---|---|
| 1 | S1 | **Capture and receive an appointment reminder** (quick capture, local-TZ appointment & 5m–30d lead, Web Push + local worker, missed-reminder fallback) | 5 | 8 | MVP | **Partly** *(MVP core done)* | Capture, scheduling, local worker, missed fallback, and Firefox background-tab push are verified. Chrome/Edge Windows 11 push matrix and 99%/60s operating-period measurement were deferred beyond the prototype. |
| 2 | S2 | **Capture and correct notes and tasks** (shared quick capture, deterministic pre-save type suggestion, inline override, Inbox visibility) | 5 | 3 | MVP | **Done** | Implemented and covered by automated Django + JS parity tests. Timed ≤5s student usability study deferred beyond the prototype. |
| 3 | S3 | **Review and complete actionable items** (Today/Upcoming local-date grouping, optional task due date/time, persistent completion) | 5 | 5 | MVP | **Done** | Implemented across `/` (`today.html`), `/items/<id>/edit/`, and `/items/<id>/complete/` with full automated test coverage. |
| 4 | S4 | **Organize items with tags and lists** (predefined tags, multi-tag OR filtering in Inbox, mixed-type lists with max 1 list per item) | 4 | 5 | MVP+ | **Done** | Implemented with `Tag`, `OrganizerList`, Inbox OR filtering, and `/lists/` views + automated tests. |
| 5 | S5 | **Local AI chatbot — Ask & retrieve** (Ollama `qwen3:1.7b`, database-grounded task/reminder Q&A, persistent clearable history, graceful fallback when offline) | 4 | 8 | Bonus AI | **Partly** *(prototype done)* | Local-only retrieval, history, clear, and offline fallback work and pass tests + 16 GB laptop CPU benchmark (median 2.68s < 5s). Representative 4–8 GB RAM device benchmark and ≥98% parsing target deferred. |
| 6 | S6 | **Local AI chatbot — Create & safely manage tasks/reminders** (natural-language create/edit/complete/cancel/delete with server-owned confirmation & ambiguity selection) | 4 | 8 | Bonus AI | **Done** | Implemented with strict Pydantic DTOs, server-owned `ChatAction` confirmation lifecycle, and safety/remediation tests. |
| 7 | S7 | **Local AI chatbot — Organize notes, tags, and lists in chat** (create/search notes, predefined & course-specific tags, list creation and assignment) | 3 | 5 | Bonus AI | **Done** | Implemented with `Tag.Scope.COURSE` separation and confirmed write actions; covered by automated tests. |
| 8 | B1 | **Re-enable chat-cancelled reminder at same time in Edit UI** | 2 | 2 | Deferred | **Not done** | Deferred at epic closure (`organizer/views.py` `schedule_unchanged` edge case; workaround: change time/lead by 1 minute). |
| 9 | B2 | **Non-blocking pending UI for chat inference & 15s timeout alignment** | 2 | 3 | Deferred | **Not done** | Synchronous Django view handles inference before redirect (90s adapter timeout); deferred to v2. |
| 10 | B3 | **Multi-user login & cloud sync** | 1 | 13 | Out of scope | **Not done** | Explicitly out of scope for the single-student local prototype (split required if pursued in v2). |

## Summary

- **MVP Must-Haves (input, list, mark as done, persistent SQLite storage, auto-load on start):** 100% completed.
- **Bonus AI Features:** Completed locally via Ollama (`qwen3:1.7b`) with grounded retrieval, natural-language task/reminder creation & management, and tagging/list organization.
- **Deferred items:** Hardware/multi-browser acceptance measurements and minor UX polish tracked in [`_bmad-output/epic-student-notes-todos/deferred-work.md`](../_bmad-output/epic-student-notes-todos/deferred-work.md).
