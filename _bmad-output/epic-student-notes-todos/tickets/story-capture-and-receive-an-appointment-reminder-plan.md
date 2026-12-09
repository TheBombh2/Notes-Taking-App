---
title: 'Capture and receive an appointment reminder'
type: feature
ticket: '1'
created: '2026-12-03'
status: built
baseline_revision: '8cb76f9ee41ea15ae6e1b0e7981717c2d39a83d3'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Students need to capture reminders before entering appointment details and receive a timely alert at a chosen lead time without losing reminders or sending stale alerts.

**Approach:** Build the Django/SQLite capture inbox, editable local-time schedule, bounded-retry worker, and browser push path; keep unavailable or missed reminders visible.

## Boundaries & Constraints

**Always:** Capture before type or appointment details; use deterministic local suggestions. Store appointment instants consistently and display local time. Keep one idempotent schedule per reminder and enforce 5-minute to 30-day leads. Suppress stale pushes, preserve in-app reminders, protect subscription secrets, and use CSRF for registration.

**Never:** Add login, cloud delivery, external classification, duplicate-reminder flows, or unsupported delivery promises. Leave note/task correction (2) and Today/Upcoming management (3) to their stories. Keep the Windows 11 browser matrix and 60-second provider target.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Quick capture | Reminder cue, no type/time | Saved Reminder appears in inbox | Reject invalid content; no partial schedule |
| Lead bounds | 5 minutes / 30 days and values outside range | Accept boundaries; reject out-of-range | Preserve existing schedule |
| Edit or repeat | Repeat unchanged input; edit appointment/lead | One schedule; edits reset attempts and rearm only if future | Past time becomes missed |
| Cancel schedule | Delete or change kind | Cancel pending schedule | No deliverable non-reminder schedule |
| Unavailable delivery | Host resumes late, subscription expires, permanent failure, denied/unsupported | Missed/in-app state; disable expired subscription and prompt re-enable | Never send stale push |
| Transient delivery | Temporary push errors | Retry at 3/6/12 seconds, timeout at 5 seconds, stop at 60 seconds | Mark missed; collapse duplicates |

</frozen-after-approval>

## UX Review Criteria Addendum

Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved delivery or reminder behavior.

- Review Today/Inbox capture, Edit reminder timing, and Notification settings against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md) and [EXPERIENCE.md](../ux-epic-student-notes-and-todos/EXPERIENCE.md). Keep the type suggestion visible before Add and retain the reminder timing and permission states.
- At 390px and 1440px viewport widths, preserve readable labels, visible focus, and existing empty/error/unavailable messaging without horizontal scrolling.

## Code Map

- `manage.py`, `config/`, `requirements.txt` -- new Django/SQLite runtime; no app or package manifest exists.
- `organizer/models.py`, `organizer/migrations/` -- new entry, one-to-one reminder schedule, and push subscription storage.
- `organizer/forms.py`, `views.py`, `urls.py`, `queries.py`, `templates/` -- capture, inbox, edit, settings, and validation paths.
- `organizer/services/`, `organizer/management/commands/send_due_reminders.py` -- deterministic classification, schedule transitions, push sending, and worker.
- `organizer/static/organizer/service-worker.js`, `organizer/tests/` -- background push behavior and new focused tests.
- `README.md` -- local setup and Task Scheduler instructions.
- `_bmad-output/epic-student-notes-todos/tickets/story-capture-and-receive-an-appointment-reminder.md` -- authoritative behavior; do not edit the ticket.

## Tasks & Acceptance

**Execution:**
- [x] `requirements.txt`, `manage.py`, `config/` -- create runnable Django/SQLite setup with timezones and compatible dependencies.
- [x] `organizer/models.py`, `organizer/migrations/` -- persist entries, unique reminder schedules, subscriptions, and explicit delivery state.
- [x] `organizer/services/classification.py`, `organizer/forms.py`, `organizer/views.py`, `organizer/urls.py`, `organizer/queries.py` -- implement capture-first inbox, Reminder suggestion, appointment edits, and schedule reconciliation; leave story 2 correction flows out.
- [x] `organizer/templates/`, `organizer/static/organizer/` -- build inbox/edit/settings UI and permission-on-action service-worker push, expiry, tag, and click handling.
- [x] `organizer/services/reminders.py`, `organizer/services/web_push.py`, `organizer/management/commands/send_due_reminders.py` -- implement transactional claims, 10-second polling, bounded retries, expiry, idempotency, and missed states.
- [x] `organizer/tests/` -- cover capture, time/bounds, edits, duplicates, cancellation, retries, expiry, missed states, and worker restart.
- [x] `README.md` -- document Windows Task Scheduler setup, browser prerequisites, and provider-acceptance measurement.

**Acceptance Criteria:**
- Given a capture with a reminder cue and no type/time, when submitted, then a saved suggested Reminder appears in the unified inbox.
- Given a valid appointment and lead, when saved or edited, then local display and send time agree; the sole schedule updates, attempts reset, and future schedules rearm. Unchanged submissions are idempotent; past times become missed.
- Given a reminder is deleted or changed away from Reminder, when saved, then its pending schedule is cancelled.
- Given stated delivery prerequisites, when a due time arrives, then supported background Chrome, Edge, or Firefox on Windows 11 shows a clickable notification within 60 seconds and at least 99% of eligible schedules are accepted by the provider within 60 seconds in the documented measurement.
- Given delivery is unavailable, when the app or worker next runs, then reminders remain visible, stale pushes are suppressed, and missed/unavailable state is explained; expired subscriptions are disabled and prompt re-enablement.
- Given temporary errors or worker restart, when the worker runs, then it uses 3/6/12-second retries, a 5-second timeout, 10-second polling, a 60-second cutoff, and does not duplicate accepted notifications.
- Given the documented logon task is configured, when the student logs in, then one worker starts and restarts on failure without duplicate workers.

## Implementation Notes

- Implemented the local Django application, persistent reminder lifecycle, Web Push worker, browser settings, and Windows setup guide; rejected incomplete enabled subscriptions before persistence.
- Added regression tests for schedule-preserving validation, retry deadlines/timeouts, worker single-instance locking, notification expiry/tagging/click-through, and delivery fallback copy.
- Validation passed: 34 Django tests, 2 Node service-worker tests, Django system check, migration consistency, and a migrated one-scan worker run.
- Live Web Push delivery on the supported browser matrix and the 99% provider-acceptance measurement remain unverified pending VAPID configuration and real-browser operation.

## Plan Change Log

## Review Triage Log

- `high` — `patch` — Relative `STATIC_URL` made nested-page static assets resolve under the route, preventing the timezone JavaScript from setting the browser zone; changed it to `/static/` and added a nested edit-page assertion.
- `medium` — `patch` — App refresh left overdue `SENDING` schedules unmarked when the worker had crashed; it now marks old pending/sending schedules missed and clears claims, with an inbox regression test.
- `false` — `false` — The review diff spans later stories: Story 3's task completion route and split Today/Upcoming queries were added in `e990bbb`, while Story 1 initially showed upcoming reminders only; the reported Story 1 task-management boundary violation is not present.
- `medium` — `defer` — One Firefox provider-accepted reminder does not verify the supported-browser matrix or the 99%/60-second target; the acceptance plan records no representative eligible-schedule measurement.

## Design Notes

- Follow the architecture's Django-rendered pages and single `organizer` app; keep services responsible for classification, schedule transitions, and push sending.
- Treat provider acceptance as the measurable delivery event, not proof of OS display. Record timestamps and expose enough local evidence to calculate the eligible-schedule 99%/60-second target.
- The architecture leaves dependency versions to implementation; select compatible maintained Django and Web Push dependencies based on the available Python runtime, and record the choice in `requirements.txt`.

## Verification

**Commands:**
- `python manage.py test organizer` -- expected: all capture, schedule, worker, and view tests pass.
- `python manage.py check` -- expected: no Django configuration or model errors.
- `node --test organizer/tests/service_worker.test.cjs` -- expected: expired pushes are suppressed and click/tag behavior passes.

**Manual checks:**
- Configure the documented Task Scheduler job; restart a crashed worker and verify one process, 10-second polling, and no duplicate delivery.
- Verify background delivery/click-through on supported Windows 11 browsers and denied, unsupported, expired, and stale-push fallbacks.
- Measure provider acceptance from calculated send time; verify at least 99% of eligible schedules meet 60 seconds.

## Code Review

### 2026-12-04
**Code review complete.** 0 decision-needed, 1 patch, 0 defer, 0 rejected.

- [x] [Review][Patch] A slow reminder can make later claimed reminders miss their delivery window [organizer/services/dispatch.py:60]
