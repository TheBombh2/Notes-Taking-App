---
tracker_id: ""
type: epic
title: "Student notes and todos"
parent: none
sources:
  - _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
companions:
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
after: []
refined: true
risk: medium
---

# Student notes and todos

## Description

Give students one quick place to capture thoughts, notes, tasks, and reminders, while reducing manual sorting and making upcoming actions easier to find.

## Outcome

Students can capture and find their notes and actionable items with less sorting, and receive appointment reminders at a lead time they choose; demonstrate reminder success by verifying delivery against the selected lead time.

## Requirements

- R1: Students can capture a note, task, or reminder through one quick-capture entry point and find it in an inbox; verify each item appears there after capture. (E01-FR-01)
- R2: The app suggests whether captured content is a note, task, or reminder, and students can correct the suggestion; verify a changed type is reflected in the saved item. (E01-FR-02)
- R3: Students can set an appointment date/time using their device-local timezone; the appointment is displayed and notification timing is calculated in that timezone. They can choose a custom lead interval from 5 minutes to 30 days and receive a browser notification no more than one minute after the selected notification time in supported configurations while the host is awake and connected, the reminder worker is running, notification permission is granted, and the subscription is valid; verify timezone handling, the saved appointment and interval, and notification timing. (E01-FR-04, E01-FR-05)
- R4: Students can see current and upcoming actionable items in a Today/Upcoming view; tasks may have an optional due date and time, and students can mark tasks complete. Verify dated items appear in the appropriate view and a task's completion state is saved. (E01-FR-03)

## Constraints

- C1: Quick capture must not require choosing a separate item type or completing a multi-field form before entering content.
- C2: The prototype is local to one student's device, requires no login, and uses Django with SQLite.
- C3: Browser and background notification delivery depend on supported browser and operating-system configurations.

## Done when

- A student can capture notes, tasks, and reminders from the same entry point and locate each in the inbox.
- Suggested item types can be corrected, and the saved item reflects the correction.
- In a student capture test, median time from the test prompt to inbox visibility is no more than 5 seconds.
- The single-student prototype can be accessed locally without requiring login.
- In a supported browser/OS configuration, an appointment displayed and calculated in the device-local timezone receives a notification no more than one minute after the selected notification time while delivery prerequisites hold; offline/asleep-host handling follows the in-app missed-reminder fallback, and background-tab delivery is verified.
- The Today/Upcoming view surfaces current and upcoming actionable items in the appropriate grouping; tasks can have optional due dates and times, and a task's completion state can be saved.

## Boundaries

- A comprehensive productivity suite with complex project-management workflows is outside this epic.

## References

- product requirements — [Epic product requirements](./prd-epic-student-notes-todos/prd-epic-student-notes-todos.md)
- architecture — [Django and SQLite design](./arch-epic-student-notes-todos/arch-epic-student-notes-todos.md)

## Notes

- Assumption: Measure capture time from presentation of the test prompt until the item appears in the inbox; this measurement convention is in the PRD but was not separately confirmed.
- Decision: 2026-12-03 — Target a local single-student prototype using Django and SQLite.
- Decision: 2026-12-03 — Appointment reminders use a specific date and time and browser notifications, including background delivery where supported.
- Decision: 2026-12-03 — Adopt the final PRD's median capture target, custom lead intervals from 5 minutes to 30 days, and one-minute notification-lateness target; these supersede earlier matching product questions.
- Decision: 2026-12-03 — E01-OQ-01 through E01-OQ-03 were resolved by Product; E01-OQ-04 through E01-OQ-08 are resolved in the architecture companion. The corresponding stories are no longer blocked by these questions.
- Decision: 2026-12-03 — Appointment entry, display, and notification calculation use the student's device-local timezone; resolves E01-OQ-01.
- Decision: 2026-12-03 — Tasks may have an optional due date and time, and students can mark tasks complete; resolves E01-OQ-02.
- Decision: 2026-12-03 — Local device access is sufficient; login is not required for this single-student prototype, resolving E01-OQ-03.
- Decision: 2026-12-03 — These decisions supersede E01-OQ-01 through E01-OQ-03 in the adopted PRD and architecture companion; this epic is authoritative for the resolved product behavior.
- Decision: 2026-12-03 — E01-OQ-04 through E01-OQ-08 are resolved in the [architecture companion](./arch-epic-student-notes-todos/arch-epic-student-notes-todos.md#invariants-and-decisions). The supported notification matrix is current stable desktop Chrome, Edge, and Firefox on Windows 11 with the tab in the background; the local worker polls every 10 seconds with bounded retries; overdue reminders are marked missed rather than sent stale; classification is deterministic and local; each reminder has one editable schedule.
- Decision: 2026-12-03 — Approved a risk-first, three-journey story order: prove appointment reminder delivery through the shared capture/inbox foundation, complete capture and type correction, then deliver Today/Upcoming task and reminder management.
- Decision: 2026-12-03 — Today/Upcoming grouping: Today includes undated incomplete tasks and items due today or overdue, plus appointments scheduled today; Upcoming includes later-dated tasks and appointments; completed tasks leave the active views.
- Note: Story entries and refined story contracts are maintained under ./tickets/.
