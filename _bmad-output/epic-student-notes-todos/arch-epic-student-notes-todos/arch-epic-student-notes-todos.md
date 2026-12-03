---
title: "Django and SQLite design for student notes and todos"
status: final
updated: "2026-12-03"
sources:
  - _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
  - https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-notes
  - https://docs.djangoproject.com/en/6.1/topics/i18n/timezones/
  - https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API
  - https://developer.mozilla.org/en-US/docs/Web/API/Push_API
  - https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerRegistration/showNotification
companions: []
---

# Django and SQLite design for student notes and todos

## Table of Contents

- [Purpose and scope](#purpose-and-scope)
- [Architecture overview](#architecture-overview)
- [Pages and components](#pages-and-components)
- [Django organization](#django-organization)
- [Persistence model](#persistence-model)
- [Capture and reminder flows](#capture-and-reminder-flows)
- [Local runtime and browser constraints](#local-runtime-and-browser-constraints)
- [Verification outline](#verification-outline)
- [Invariants and decisions](#invariants-and-decisions)
- [Stack](#stack)
- [Spine impact and deferred](#spine-impact-and-deferred)
- [Open questions](#open-questions)
- [References](#references)

## Purpose and scope

This is an implementation-facing design for the [student notes-and-todos epic](../epic-student-notes-todos.md). The workspace has no application source yet, so this is a greenfield design using the requested Django and SQLite stack.

Confirmed inputs are a local, single-student prototype with no login; one capture inbox with correctable note/task/reminder suggestions; tasks with optional due date/time and completion; and appointment reminders in the device-local timezone with a 5-minute-to-30-day lead interval. This design resolves architecture questions E01-OQ-04 through E01-OQ-08; Product's E01-OQ-01 through E01-OQ-03 decisions are recorded in the [epic ticket](../epic-student-notes-todos.md).

The design uses Django-rendered pages and small JavaScript enhancements, not a single-page application. Browser delivery's one-minute target applies only when its explicit operating prerequisites hold; offline/asleep-host fallback is a missed in-app reminder, not late push delivery.

## Architecture overview

```mermaid
flowchart LR
    Browser[Student browser]
    Django[Django views and forms]
    Services[Capture and reminder services]
    ORM[Django ORM]
    DB[(SQLite)]
    Timer[Local scheduled command]
    Sender[Web Push sender]
    Push[Browser push service]
    Worker[Service worker]
    OS[Browser and operating-system notification]

    Browser --> Django
    Django --> Services
    Services --> ORM
    ORM --> DB
    Timer --> Services
    Services --> Sender
    Sender --> Push
    Push --> Worker
    Worker --> OS
    Browser -->|registers push subscription| Django
```

Django owns request handling, validation, page rendering, and persistence. A single `organizer` app owns the notes, tasks, reminders, and notification settings. The browser handles permission and service-worker registration; it does not own the reminder schedule.

## Pages and components

| Page | Route | Main content | Reusable components |
|---|---|---|---|
| Today | `/` | Quick capture followed by Today and Upcoming actionable items | `QuickCapture`, `TodayUpcoming`, `ItemRow` |
| Inbox | `/inbox/` | Unified list of captured notes, tasks, and reminders | `QuickCapture`, `InboxList`, `ItemRow`, `TypeSuggestion` |
| Edit item | `/items/<id>/edit/` | Edit content, correct suggested type, and—when a reminder—set appointment date/time and lead time | `ItemForm`, `TypeSuggestion`, `ReminderTimingFields` |
| Notification settings | `/settings/notifications/` | Enable or disable this browser's notification subscription and show permission state | `BrowserNotificationSetup`, `NotificationStatus` |

Quick capture is embedded on Today and Inbox and posts to `POST /items/`; there are no separate initial-create flows for notes, tasks, and reminders.

```text
Today
------------------------------------------------
Notes & todos        Today     Inbox    Settings

[ Capture a thought, task, or reminder... ] [Add]
Suggested type: Task                         [Change]

Today
  [item row: text, type, time]

Upcoming
  [item row: text, type, appointment time]
```

`QuickCapture` accepts the thought before asking for more detail. The server returns a type suggestion that the student can accept or correct. `ReminderTimingFields` appears only after an item is treated as a reminder, keeping reminder details out of the initial capture form.

## Django organization

```text
config/
  settings.py
  urls.py
organizer/
  models.py
  forms.py
  urls.py
  views.py
  queries.py
  services/
    classification.py
    reminders.py
    web_push.py
  management/commands/
    send_due_reminders.py
  templates/organizer/
    today.html
    inbox.html
    item_edit.html
    notification_settings.html
    partials/
  static/organizer/
    service-worker.js
```

Keep views thin: forms validate input, query helpers build Today/Upcoming lists, and services own classification and reminder scheduling. `classification.py` exposes a local deterministic suggestion operation: explicit reminder phrases suggest Reminder, task markers/action phrases suggest Task, and otherwise the suggestion is Note. Ambiguous text defaults to Note. The student can always correct the suggestion; no external AI service is used without a separate product and privacy decision.

## Persistence model

| Model | Responsibilities | Design fields |
|---|---|---|
| `Entry` | One captured note, task, or reminder | `body`, final `kind`, optional task `due_at`, `completed_at`, `created_at`, `updated_at` |
| `ReminderSchedule` | The single notification schedule for a reminder entry | Unique one-to-one `entry`, timezone-aware `appointment_at`, `lead_seconds` (5 minutes to 30 days), calculated `send_at`, `state`, `attempt_count`, `next_attempt_at`, `accepted_at` |
| `PushSubscription` | Store a browser's Web Push subscription | Subscription endpoint and key material, creation time, enabled state |

The suggested kind is transient; `Entry.kind` stores the student's final choice after any correction. Tasks can have an optional due date/time and a saved completion state. Interpret appointment input in the device-local timezone, store datetimes consistently in UTC, and calculate `send_at` from the saved appointment and lead interval. A provider accepting a push message is not proof that the browser or operating system displayed it.

Use Django migrations for schema changes. Keep timezone support enabled: Django stores datetimes in UTC and converts them for display. A reminder update recalculates `send_at` from `appointment_at` and the selected lead duration in one database transaction. This is a local single-student prototype and does not require login.

## Capture and reminder flows

### Capture and correction

1. The student submits text from `QuickCapture`.
2. `EntryForm` validates the text; the classification service returns a suggestion.
3. The view saves the entry and suggested initial kind, then renders the item with a visible correction control.
4. A correction POST validates and saves the final `Entry.kind`.

The service boundary allows the suggestion method to change without changing page routes or the persisted entry contract.

### Reminder delivery

1. The student edits a reminder, entering its appointment date/time and a lead duration from 5 minutes to 30 days.
2. `ReminderService` stores the schedule and calculates `send_at`.
3. One long-running `send_due_reminders` management command polls for due schedules every 10 seconds. Windows Task Scheduler starts it at user logon and restarts it on failure; prevent multiple worker instances.
4. The worker claims due schedules transactionally and submits them to Web Push. On transient errors it retries after 3, 6, then 12 seconds, with a five-second request timeout, and stops retrying at the one-minute deadline. An expired-subscription response disables that subscription immediately.
5. The push payload carries an expiry and stable schedule identifier. The service worker checks expiry before display, uses the schedule identifier as the notification tag to collapse retry duplicates, and routes a click on a valid notification back to the reminder.
6. Record provider acceptance as `accepted`, not as proof of display. Schedules that miss their deadline or encounter a permanent delivery failure become `missed`.

The operational target is at least 99% of eligible due schedules accepted by the push service within one minute, measured from `send_at` to `accepted_at` in the local database. Eligibility requires the supported browser/OS configuration, awake host, running worker, working network, granted permission, and valid subscription. This is an operational target, not a provider or OS delivery SLA.

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Sending: due and claimed
    Sending --> Accepted: provider accepts
    Sending --> Pending: transient error, retry window remains
    Sending --> Missed: deadline or permanent failure
    Pending --> Missed: due while host or subscription unavailable
    Pending --> Cancelled: reminder removed or changed away from reminder
    Accepted --> Pending: appointment or lead edited
```

## Local runtime and browser constraints

SQLite is the requested local store and is officially supported by Django. Keep the web process, SQLite file, and scheduled command on the same host; use migrations and back up the database file. Revisit the database and ownership model if hosted multi-student use or concurrent writes become a requirement.

Browser notifications require user permission and a secure context. Ask for permission only after a clear user action in Notification Settings. Background delivery uses a service worker and the Push API. The acceptance matrix is current stable desktop Chrome, Edge, and Firefox on Windows 11, with the application tab in the background; a fully closed browser and other browser/OS combinations are outside acceptance. Unsupported configurations retain in-app reminders and receive an explanation. Require browser and OS notification settings to allow display.

The one-minute target applies only while the host is awake, the worker is running, network is available, permission is granted, and the subscription is valid. If the host is asleep/offline, mark overdue schedules missed when the app or worker next runs and do not send stale pushes. If the push service reports an expired subscription, disable it, mark the due schedule missed, keep reminders visible, and ask the student to re-enable notifications. If permission is denied or the browser is unsupported, leave reminders available in-app.

Treat subscription endpoints and keys as secrets, do not expose or log them, and protect subscription registration with Django CSRF protections. The service worker suppresses a push that arrives after its payload expiry.

## Verification outline

- Django tests cover capture, suggested-type correction, reminder schedule calculation including the 5-minute and 30-day bounds and out-of-range rejection, and Today/Upcoming query boundaries.
- Scheduler tests cover the 10-second due scan, transactional claiming, idempotent duplicate submissions, transient retries, permanent subscription expiry, missed deadlines, and the one-minute boundary.
- Browser verification covers current stable Chrome, Edge, and Firefox on Windows 11 with a background tab, plus permission denied, expired subscription, and unsupported-browser fallback.
- End-to-end tests compare displayed time with `send_at` and verify the one-minute target when the host, worker, network, permission, and subscription prerequisites hold.

## Invariants and decisions

### AD-1 — Supported notification configurations
- **Binds:** E01-FR-05 and the one-minute reminder-lateness target.
- **Prevents:** Claims of delivery support outside a tested browser/OS configuration.
- **Rule:** Acceptance support is current stable desktop Chrome, Edge, and Firefox on Windows 11, with the application tab in the background. The browser process being closed and other OS/browser combinations are outside acceptance; unsupported configurations retain in-app reminders and receive an explanation.
- **Why:** The local prototype needs a small, testable support boundary; browser notifications are permission- and OS-dependent.
- [ADOPTED]

### AD-2 — Local reminder dispatch
- **Binds:** E01-FR-05 and its one-minute lateness target.
- **Prevents:** Adding a task queue or relying on coarse periodic scheduler intervals.
- **Rule:** Run one management-command worker continuously, polling every 10 seconds. Retry transient errors after 3, 6, and 12 seconds, use a five-second request timeout, and stop at 60 seconds after `send_at`. Target at least 99% provider acceptance within 60 seconds for eligible schedules. Provider acceptance is not proof of OS display.
- **Why:** The local SQLite prototype can meet its timing objective without distributed job infrastructure.
- [ADOPTED]

### AD-3 — Unavailable host or subscription
- **Binds:** E01-FR-05 and the Product-approved E01-OQ-06 fallback.
- **Prevents:** A false promise of punctual delivery while the local host is unavailable or stale alerts on reconnect.
- **Rule:** If a schedule is overdue when the worker resumes, mark it missed and show the missed state in-app; never send a stale push. On expired subscription, disable it, mark the due schedule missed, keep the reminder visible, and prompt the student to re-enable notifications.
- **Why:** A local sender cannot dispatch while asleep/offline; the in-app state preserves the reminder without implying late delivery is timely.
- [ADOPTED]

### AD-4 — Deterministic capture classifier
- **Binds:** E01-FR-02.
- **Prevents:** External data transfer, model cost, or an unapproved probabilistic dependency for type suggestions.
- **Rule:** Classify case-insensitively with ordered text rules: "remind me", "don't let me forget", or `reminder:` suggests Reminder; `todo:`, `[ ]`, or a leading verb from `call`, `email`, `finish`, `submit`, `study`, `prepare`, `buy`, `read`, `review`, `pay`, `schedule`, `complete`, or `write` suggests Task; otherwise suggest Note. Reminder cues take precedence over task cues, and a date alone does not imply Reminder. Suggestions never block capture and remain correctable. Do not add external AI without a separate Product/privacy decision.
- **Why:** This is the least complex reversible approach for a local prototype.
- [ADOPTED]

### AD-5 — One schedule per reminder
- **Binds:** E01-FR-04 and E01-FR-05.
- **Prevents:** Multiple active notifications from duplicate saves or edits.
- **Rule:** Enforce one `ReminderSchedule` per reminder entry; there is no duplicate-reminder action in this prototype. Repeated schedule submissions for one entry update that row and are idempotent when values are unchanged. Editing appointment time or lead recalculates `send_at`, resets delivery attempts, and re-arms the row when the new send time is in the future, including after a prior accepted delivery. A past send time becomes missed; deleting or changing the entry away from Reminder cancels its pending schedule. Use the schedule identifier as the notification tag so retries collapse to one visible notification where the browser supports tags.
- **Why:** A single mutable schedule matches the one-reminder/one-appointment flow and makes edits predictable.
- [ADOPTED]

## Stack

- Django with SQLite, on the same local host as the reminder worker.
- Browser UI: Django-rendered pages, service worker, Notifications API, and Web Push.
- No application source exists yet; dependency versions and concrete migration names are deferred to implementation.

## Spine impact and deferred

No parent architecture spine or cross-epic contract exists. Per-story implementation details remain for `bmad-build`; the decisions above are the shared epic contracts.

## Open questions

None for this epic's E01-OQ-04 through E01-OQ-08. Product decisions E01-OQ-01 through E01-OQ-03 are recorded in the [epic ticket](../epic-student-notes-todos.md) and [product requirements](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md).

## References

- [Django database notes](https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-notes)
- [Django time zone support](https://docs.djangoproject.com/en/6.1/topics/i18n/timezones/)
- [Notifications API](https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API)
- [Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API)
- [ServiceWorkerRegistration.showNotification()](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerRegistration/showNotification)
