---
title: "Student notes and todos — epic product requirements"
status: final
updated: 2026-12-03
sources:
  - _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
companions: []
---

# Student notes and todos — epic product requirements

## Outcome

Students can capture notes, tasks, and reminders through one quick entry point, find actionable items in Today/Upcoming, and receive appointment notifications at a chosen lead time.

## Scope and boundaries

In scope:

- A local, single-student prototype using Django and SQLite.
- Local device access is sufficient; login is not required.
- One capture entry point for notes, tasks, and reminders, with suggested types that the student can correct.
- A unified inbox and a Today/Upcoming view for actionable items.
- Tasks may have an optional due date/time and can be marked complete.
- Appointment reminders use the device-local timezone, a specific date and time, custom lead intervals from 5 minutes to 30 days, and browser notifications, including background delivery where supported.

Out of scope:

- A comprehensive productivity suite with complex project-management workflows.
- Multi-student or shared-workspace capabilities.

The page, component, persistence, and delivery design is in the [Django and SQLite architecture companion](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md).

## Functional requirements

- **E01-FR-01 — Unified capture:** A student can enter a note, task, or reminder through one capture entry point and find it in the inbox. Verify by capturing each type through the same entry point and confirming it appears in the inbox.
- **E01-FR-02 — Correctable type suggestion:** The app suggests whether captured content is a note, task, or reminder, and the student can correct the suggestion. Verify that a correction is reflected in the saved item.
- **E01-FR-03 — Today and Upcoming:** The student can see actionable items that need attention now and next; tasks may have an optional due date/time and can be marked complete. Verify that current and upcoming dated items appear in the appropriate view and task completion is saved.
- **E01-FR-04 — Appointment timing:** The student can enter an appointment date/time in the device-local timezone and a custom notification lead interval from 5 minutes to 30 days. Verify that the reminder retains the selected appointment and interval and rejects values outside that range.
- **E01-FR-05 — Browser reminder:** In a supported browser/OS configuration, while the host is awake and connected, the reminder worker is running, notification permission is granted, and the subscription is valid, the student receives a browser notification no later than one minute after the selected notification time. If the host is asleep or offline when a reminder is due, the app marks it missed and shows that state when next opened rather than sending a stale notification; if the subscription expires, the app keeps the reminder visible and asks the student to re-enable notifications.

## Success measures

| Measure | Target | Verification |
|---|---|---|
| Quick-capture duration | Median of 5 seconds or less in a student capture test | Measure from the test prompt to the captured item appearing in the inbox. The test protocol is an assumption and should be confirmed before the test. |
| Reminder lateness | No more than 1 minute after the selected notification time while delivery prerequisites remain available | Compare the scheduled notification time with the observed browser notification time on each supported configuration, with the host awake, worker running, network available, permission granted, and subscription valid. This is an acceptance target, not a guarantee during OS or push-service delays. |

## Constraints

- Quick capture must not require choosing an item type or completing a multi-field form before entering content.
- The prototype is for one local student; multi-student data separation is not part of this epic.
- Notification support for this prototype is current stable desktop Chrome, Edge, and Firefox on Windows 11. The tested background case is a non-foreground browser tab; a fully closed browser and other browser/OS combinations are not supported acceptance configurations.
- The notification channel is browser push; delivery depends on browser and operating-system support, permission, network access, and an active subscription.

## Notification failure behavior

- When the host is asleep or offline at the selected notification time, the reminder remains visible and is marked missed when the app or reminder worker next runs. Do not send a stale push notification after reconnect.
- When a push service reports that a subscription has expired, disable that subscription, mark the due reminder missed, and show a clear prompt to re-enable notifications. Keep the reminder visible; do not silently delete it.
- If notifications are unsupported or permission is denied, keep the in-app reminder visible and explain that browser notifications are unavailable.

## Assumptions

- The 5-second measure starts when the student receives a capture prompt and ends when the captured item appears in the inbox. This operationalizes the user's selected target without changing it.

## Open questions

- None. Product questions E01-OQ-01 through E01-OQ-03 are settled in the [epic ticket](../epic-student-notes-todos.md); architecture questions E01-OQ-04 through E01-OQ-08 are resolved in the [architecture companion](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md#invariants-and-decisions).
