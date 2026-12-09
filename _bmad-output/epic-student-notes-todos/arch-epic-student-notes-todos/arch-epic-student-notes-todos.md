---
title: "Django and SQLite architecture for student notes and todos"
template: arch-epic
version: 1.0.0
status: final
created: "2026-12-03"
updated: "2026-12-04"
sources:
  - ../epic-student-notes-todos.md
  - ../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
  - ../tickets/story-capture-and-receive-an-appointment-reminder.md
  - ../tickets/story-capture-and-correct-notes-and-tasks.md
  - ../tickets/story-review-and-complete-actionable-items.md
  - ../ux-epic-student-notes-and-todos/EXPERIENCE.md
  - ../../../organizer/models.py
  - ../../../organizer/forms.py
  - ../../../organizer/queries.py
  - ../../../organizer/views.py
  - ../../../organizer/services/classification.py
  - ../../../organizer/services/reminders.py
  - ../../../organizer/services/dispatch.py
  - ../../../organizer/services/web_push.py
  - ../../../organizer/management/commands/send_due_reminders.py
  - ../../../organizer/static/organizer/service-worker.js
  - ../../../organizer/migrations/0001_initial.py
  - ../../../config/settings.py
  - ../../../requirements.txt
  - ../../../README.md
  - https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-notes
  - https://docs.djangoproject.com/en/6.1/topics/i18n/timezones/
  - https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API
  - https://developer.mozilla.org/en-US/docs/Web/API/Push_API
  - https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerRegistration/showNotification
companions: []
---

# Django and SQLite architecture for student notes and todos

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

This is the implementation-facing design for the [student notes-and-todos epic](../epic-student-notes-todos.md), grounded in the existing Django application. It records both shipped behavior and the target architecture for the settled requirements in the [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md). The prototype remains local to one student, requires no login, and uses Django-rendered pages with SQLite.

The reminder, capture/correction, and Today/Upcoming journeys have implementation in the repository. The latest PRD also requires predefined tags, tag filtering, and user-created lists; those capabilities are not present in the current models or routes and are target work, not shipped functionality. The current capture view classifies on submission and corrects type later, while the latest PRD requires the suggested type to be preselected and correctable before that submission. The PRD is the product contract; the existing story ticket and UI are behind it and must not be read as proof that the newer behavior is implemented.

This design keeps browser push delivery bounded by its explicit prerequisites. The one-minute target measures provider acceptance while the host is awake and connected, the worker is running, permission is granted, and the subscription is valid; it is not a guarantee of operating-system display.

## Architecture overview

```mermaid
flowchart LR
    Browser[Student browser]
    UI[Django-rendered pages and small JavaScript enhancements]
    Views[Django views, forms, and queries]
    Services[Classification and reminder services]
    ORM[Django ORM]
    DB[(Local SQLite)]
    Worker[Local scheduled management command]
    PushSender[Web Push service]
    Push[Browser push service]
    SW[Service worker]
    OS[Browser and operating-system notification]

    Browser --> UI
    UI --> Views
    Views --> Services
    Views --> ORM
    Services --> ORM
    ORM --> DB
    Worker --> Services
    Services --> PushSender
    PushSender --> Push
    Push --> SW
    SW --> OS
    Browser -->|registers push subscription| Views
```

Django owns validation, page rendering, and persistence. The single `organizer` app owns entries, their tags and optional list membership, reminder schedules, and push subscriptions. The browser owns notification permission, timezone discovery, the pre-save type selector, and service-worker registration; it does not own persisted item state or reminder scheduling. No external classifier or hosted application service is introduced.

## Pages and components

| Surface | Route | Current state | Target responsibility |
|---|---|---|---|
| Today and Upcoming | `/` | Shipped | Quick capture and device-local grouping of incomplete tasks and reminders |
| Inbox | `/inbox/` | Shipped | Capture and show all entries; add multi-tag filtering with OR matching |
| Edit item | `/items/<id>/edit/` | Shipped | Correct type and edit task/reminder timing; add tag assignment and one optional list |
| Lists | `/lists/`, `/lists/<id>/` | Not implemented | Create a list and show its mixed-type entries |
| Notification settings | `/settings/notifications/` | Shipped | Explain status and explicitly enable or disable this browser's subscription |

Today and Inbox share quick capture. To meet the latest PRD, the capture form must display a deterministic type selection before saving; the student can accept or change it in the same submission. Timing and organization fields remain on Edit so capture stays one-step. The existing UI instead saves the classifier result first and offers correction on Edit; this is a known implementation gap.

The existing item editor remains the shared place to assign zero or more catalog tags and either no list or one list. Inbox filters by any selected tag (OR); the Lists surface presents a selected list's entries without restricting their kinds.

## Django organization

The live application already follows a small Django monolith:

```text
config/
  settings.py
  urls.py
organizer/
  models.py
  forms.py
  queries.py
  urls.py
  views.py
  services/
    classification.py
    dispatch.py
    reminders.py
    web_push.py
  management/commands/send_due_reminders.py
  migrations/
  templates/organizer/
  static/organizer/
```

Keep views focused on request orchestration. Forms validate capture, edits, and list creation; query helpers produce Today/Upcoming, filtered inbox, and list contents; services retain the deterministic classifier and reminder schedule/dispatch behavior. Tag and list changes should stay in the existing `organizer` app and Django ORM rather than introducing a second service or API. Mutating browser requests continue to use Django CSRF protection.

For the pre-save type selection, the browser needs a local preview using the same ordered cue rules as `suggest_kind`; the submitted kind remains constrained to `Entry.Kind` on the server. Keep the two implementations covered by shared parity cases so the displayed preselection and saved value cannot drift. This avoids a network request on every keystroke and preserves local-only classification. Without JavaScript, the server may still apply the deterministic suggestion on submission, but that fallback does not provide pre-save correction.

## Persistence model

The initial migration creates `Entry`, `ReminderSchedule`, and `PushSubscription`. Existing entries need no destructive conversion for the new organization requirements.

| Model / relation | Current or target | Contract |
|---|---|---|
| `Entry` | Current, extended | `body`, final `kind`, optional task `due_at`, `completed_at`, `created_at`, `updated_at`; target adds optional list FK and a many-to-many relation to tags |
| `ReminderSchedule` | Current | One-to-one with a reminder entry; stores timezone-aware `appointment_at`, `lead_seconds` (300–2,592,000), calculated `send_at`, state, attempts, claim/retry data, and provider `accepted_at` |
| `PushSubscription` | Current | Local endpoint and key material, user agent, enabled state, creation and disable timestamps; never expose or log endpoint/key material |
| `Tag` | Target | Stable unique slug and display label for the PRD's predefined catalog; entries can have multiple tags |
| `OrganizerList` | Target | User-created list name; `Entry` has a nullable `SET_NULL` FK, so one entry can belong to at most one list while lists may contain any entry kind |

Add the organization schema with an additive migration: create the tag and list tables, add the nullable entry-to-list relation with `on_delete=SET_NULL` and entry-to-tag many-to-many relation, and seed the fixed tag catalog from the PRD. Existing entries begin untagged and without a list. Tag creation, deletion, and renaming are not user-facing operations; changing the predefined catalog is a reviewed code/data migration. A nullable list relation preserves an entry if list deletion is later supported, while list deletion itself is not part of the current requirement.

Keep the one-schedule-per-reminder uniqueness and lead-time database constraint. Updating appointment or lead recalculates `send_at` transactionally; changing away from Reminder cancels a pending schedule. Use Django migrations for all schema changes and preserve existing SQLite data.

## Capture and reminder flows

### Capture and correction

1. The student enters text in Quick capture.
2. The browser deterministically preselects Note, Task, or Reminder before submission; the student may change the selection in that same form.
3. The server validates the body and kind, persists the selected kind, and redirects to the Inbox. The saved type is visible on the entry.
4. The Edit form continues to allow later type correction; when a reminder is changed to another kind, its pending schedule is cancelled.

The classifier remains local and deterministic. Reminder cues precede task cues; task markers/action verbs suggest Task; ambiguous text and a date alone suggest Note. The existing Python classifier is the reference rule set; browser preview behavior must match it.

### Organization

1. A student edits a saved entry and assigns any number of predefined tags plus zero or one list.
2. Saving replaces that entry's tag set and list association without affecting its type, due date, or reminder schedule.
3. The Inbox filter returns entries having at least one selected tag; selecting several tags is OR, not AND. Clearing the filter returns the full Inbox.
4. The Lists index creates user lists; a list detail page shows its assigned notes, tasks, and reminders.

### Reminder delivery

1. The student edits a Reminder, entering its appointment in the device-local timezone and a lead duration from 5 minutes to 30 days.
2. `ReminderService` stores the schedule and calculates `send_at` from the saved appointment and lead interval.
3. One `send_due_reminders` management command polls every 10 seconds. Windows Task Scheduler starts it at logon and restarts it on failure; a named mutex prevents duplicate workers.
4. The worker claims due schedules transactionally and submits them to Web Push. Transient errors retry after 3, 6, then 12 seconds, with a five-second request timeout, stopping at 60 seconds after `send_at`. An expired-subscription response disables that subscription; permanent failures and expired delivery windows become missed.
5. The push payload carries an expiry and stable schedule identifier. The service worker suppresses expired payloads, uses the schedule identifier as the notification tag, and routes a valid click to the reminder.
6. Provider acceptance is recorded as `accepted`, not as proof of browser/OS display. A schedule edited to a past send time becomes missed; overdue reminders are not sent as stale pushes.

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Sending: due and claimed
    Sending --> Accepted: provider accepts within 60 seconds
    Sending --> Pending: transient failure and retry remains
    Sending --> Missed: deadline or permanent failure
    Pending --> Missed: host unavailable or delivery window elapsed
    Pending --> Cancelled: removed or changed away from Reminder
    Accepted --> Pending: appointment or lead edited to a future send time
```

## Local runtime and browser constraints

Keep the Django process, SQLite database, and scheduled worker on the same host. SQLite is the chosen local store; the database uses a 20-second connection timeout. Enable Django timezone support, interpret browser-entered appointment and task times in the browser's IANA timezone, store aware instants, and calculate local calendar boundaries for Today/Upcoming. Back up `db.sqlite3` while the worker is stopped. Revisit database and ownership boundaries only if hosted multi-student use or concurrent writes become a requirement.

Web Push requires a secure context, user permission, a valid subscription, VAPID configuration, network access, and an awake host with the worker running. Ask for permission only after a clear user action in Notification Settings. Acceptance covers current stable desktop Chrome, Edge, and Firefox on Windows 11 with the application tab in the background; a closed browser and other browser/OS combinations are outside acceptance. Unsupported or denied configurations retain in-app reminders and receive an explanation.

The one-minute target is provider acceptance within 60 seconds of `send_at` for eligible schedules. If the host is asleep/offline or the worker is stopped, mark overdue schedules missed when the application or worker next runs and never send stale pushes. If a subscription expires, disable it, mark the due schedule missed, keep the reminder visible, and ask the student to re-enable notifications.

## Verification outline

- Django tests cover capture and type-selection persistence, classifier rules and browser/server parity, type correction, and Inbox visibility.
- Organization tests cover the seeded catalog, multiple tags per entry, tags on every entry kind, OR filtering, unfiltered Inbox behavior, mixed-kind lists, and the one-list-per-entry constraint.
- Task tests cover optional local due times, Today/Upcoming calendar boundaries, completion persistence, and exclusion of notes/completed tasks from active views.
- Reminder tests cover local-time parsing, inclusive lead bounds and rejection outside them, one-to-one schedule reconciliation, transactional claiming, worker restart/locking, retry deadlines, expired subscriptions, and missed states.
- Node service-worker tests cover expiry suppression, notification tags, and click-through.
- Manual browser checks cover the supported Windows 11 matrix, background-tab delivery and click-through, denied/unsupported/expired fallbacks, and the documented provider-acceptance measurement. The 99%/60-second target is not verified by unit tests or provider acceptance alone.

## Invariants and decisions

### AD-1 — Supported notification configurations
- **Binds:** E01-FR-05 and the one-minute reminder-lateness target.
- **Prevents:** Claims of delivery support outside a tested browser/OS configuration.
- **Rule:** Acceptance support is current stable desktop Chrome, Edge, and Firefox on Windows 11, with the application tab in the background. A fully closed browser and other OS/browser combinations are outside acceptance; unsupported configurations retain in-app reminders and receive an explanation.
- **Why:** The local prototype needs a small, testable support boundary; browser notifications are permission- and OS-dependent.
- [ADOPTED]

### AD-2 — Local reminder dispatch
- **Binds:** E01-FR-05 and its one-minute lateness target.
- **Prevents:** Adding a task queue or relying on coarse periodic scheduler intervals.
- **Rule:** Run one management-command worker continuously, polling every 10 seconds. Retry transient errors after 3, 6, and 12 seconds, use a five-second request timeout, and stop at 60 seconds after `send_at`. Target at least 99% provider acceptance within 60 seconds for eligible schedules. Provider acceptance is not proof of OS display.
- **Why:** The local SQLite prototype can meet its timing objective without distributed job infrastructure.
- [ADOPTED]

### AD-3 — Unavailable host or subscription
- **Binds:** E01-FR-05 and the Product-approved missed-reminder fallback.
- **Prevents:** A false promise of punctual delivery while the local host is unavailable or stale alerts on reconnect.
- **Rule:** If a schedule is overdue when the worker or app resumes, mark it missed and show the missed state in-app; never send a stale push. On expired subscription, disable it, mark the due schedule missed, keep the reminder visible, and prompt the student to re-enable notifications.
- **Why:** A local sender cannot dispatch while asleep/offline; the in-app state preserves the reminder without implying late delivery is timely.
- [ADOPTED]

### AD-4 — Deterministic capture classifier
- **Binds:** E01-FR-01 and E01-FR-02.
- **Prevents:** External data transfer, model cost, or an unapproved probabilistic dependency for type suggestions.
- **Rule:** Classify case-insensitively with ordered text rules: reminder cues (`remind me`, `don't let me forget`, `dont let me forget`, or `reminder:`) suggest Reminder; `todo:`, `[ ]`, or a leading verb from `call`, `email`, `finish`, `submit`, `study`, `prepare`, `buy`, `read`, `review`, `pay`, `schedule`, `complete`, or `write` suggests Task; otherwise suggest Note. Reminder cues take precedence over task cues, and a date alone does not imply Reminder. Suggestions never block capture and remain correctable. Browser preselection must match the server rule set. Do not add external AI without a separate Product/privacy decision.
- **Why:** This is the least complex reversible approach for a local prototype.
- [ADOPTED]

### AD-5 — One schedule per reminder
- **Binds:** E01-FR-04 and E01-FR-05.
- **Prevents:** Multiple active notifications from duplicate saves or edits.
- **Rule:** Enforce one `ReminderSchedule` per reminder entry; there is no duplicate-reminder action in this prototype. Repeated schedule submissions for one entry update that row and are idempotent when values are unchanged. Editing appointment time or lead recalculates `send_at`, resets delivery attempts, and re-arms the row when the new send time is in the future, including after a prior accepted delivery. A past send time becomes missed; deleting or changing the entry away from Reminder cancels its pending schedule. Use the schedule identifier as the notification tag so retries collapse to one visible notification where the browser supports tags.
- **Why:** A single mutable schedule matches the one-reminder/one-appointment flow and makes edits predictable.
- [ADOPTED]

### AD-6 — Pre-save type selection
- **Binds:** E01-FR-01 and E01-FR-02.
- **Prevents:** A capture that saves a type before the student can correct the suggestion.
- **Rule:** The capture form presents a deterministic type selection before submission and submits the student's selected `Entry.Kind` with the body. The browser preview follows AD-4; the server validates the final kind. The server remains usable if the optional preview script is unavailable by applying the deterministic suggestion as the initial value.

### AD-7 — Fixed tags and OR filtering
- **Binds:** E01-FR-06 and E01-FR-07.
- **Prevents:** Divergent tag catalogs, custom tags outside the settled PRD, and accidental AND filtering.
- **Rule:** Seed the PRD-defined catalog as stable `Tag` records and expose no user CRUD for the catalog. Entries may have multiple catalog tags. Filtering by multiple selected tags returns each entry matching any selected tag exactly once; clearing the selection returns all entries.
- **Course-tag alignment:** The fixed catalog remains predefined. Local chatbot course labels are additional `Tag(scope="course")` records and may be created only after explicit confirmation. A course slug collision with a predefined tag never changes or overwrites that predefined row.

### AD-8 — At most one user list per entry
- **Binds:** E01-FR-08.
- **Prevents:** Different screens assigning an entry to multiple user-created lists.
- **Rule:** Store optional list membership as a nullable `SET_NULL` foreign key from `Entry` to `OrganizerList`. Lists may contain mixed entry kinds; assigning another list replaces the existing membership, and clearing the selection removes it.

## Stack

| Component | Current constraint |
|---|---|
| Web application | Django 6.1-compatible; `requirements.txt` allows Django `>=6.1,<6.2` |
| Persistence | SQLite via Django ORM and migrations |
| Push | `pywebpush` 2.x; `requirements.txt` allows `>=2.0,<3.0` |
| UI | Django templates, browser JavaScript, Notifications API, Push API, and service worker |
| Runtime | Local host; Windows Task Scheduler starts the reminder command on the supported Windows setup |

No new third-party dependency is needed for tags, lists, or pre-save selection.

## Spine impact and deferred

The epic ticket has no parent, and no parent architecture spine or cross-epic contract exists; no parent contract index needs updating. Per-story implementation tasks remain for `bmad-build`. The current story set does not yet include implementation contracts for E01-FR-06 through E01-FR-08, and the capture story still describes type correction after capture; align/refine those tickets against the [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md) before implementing the remaining requirements. This document does not claim those requirements are already shipped.

## Open questions

No architecture questions remain for E01-FR-01 through E01-FR-08. Product requirements define the tag catalog, OR filter, mixed-type lists, and one-list limit. The ticket alignment noted under [Spine impact and deferred](#spine-impact-and-deferred) is an implementation handoff, not an unresolved schema or runtime decision.

## References

- [Epic ticket](../epic-student-notes-todos.md)
- [Product requirements](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md)
- [Appointment reminder story](../tickets/story-capture-and-receive-an-appointment-reminder.md)
- [Capture and correction story](../tickets/story-capture-and-correct-notes-and-tasks.md)
- [Today/Upcoming story](../tickets/story-review-and-complete-actionable-items.md)
- [UX experience contract](../ux-epic-student-notes-and-todos/EXPERIENCE.md)
- [Local setup and reminder operations](../../../README.md)
- [Django SQLite notes](https://docs.djangoproject.com/en/6.1/ref/databases/#sqlite-notes)
- [Django time zone support](https://docs.djangoproject.com/en/6.1/topics/i18n/timezones/)
- [Notifications API](https://developer.mozilla.org/en-US/docs/Web/API/Notifications_API)
- [Push API](https://developer.mozilla.org/en-US/docs/Web/API/Push_API)
- [Service worker notification display](https://developer.mozilla.org/en-US/docs/Web/API/ServiceWorkerRegistration/showNotification)
