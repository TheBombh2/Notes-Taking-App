---
title: "Student notes and todos — epic product requirements"
status: final
updated: 2026-12-09
sources:
  - _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/.memlog.md
companions: []
---

# Student notes and todos — epic product requirements

## Outcome

Students can capture notes, tasks, and reminders through one quick entry point, tag and filter eligible items, organize items into lists, find actionable items in Today/Upcoming, and receive appointment notifications at a chosen lead time.

## Scope and boundaries

In scope:

- A local, single-student prototype using Django and SQLite.
- Local device access is sufficient; login is not required.
- One quick-capture entry point for notes, tasks, and reminders. Text entry may come first, and the app preselects a type that remains correctable and may be saved without a separate confirmation step. A separate local chatbot page is also in scope; it does not replace quick capture.
- A local AI chatbot for conversationally creating and managing tasks/reminders, tagging items, creating/searching notes, managing list membership, and answering questions about saved tasks and reminders. Chat history is stored locally and can be cleared.
- Predefined tags for notes, tasks, and reminders, filtering items by tag, and assigning multiple tags to an item. The complete initial tag catalog is fixed to exam, due-today, deadline, office-hours, study-group, registration, tuition, presentation, lab, advisor, campus-event, library-return, follow-up, weekly-review, admin, homework, reading, essay, research, group-project, revision, practice-test, coding, lab-report, urgent, quick-win, in-progress, waiting-on, extra-credit, submit, lecture, summary, formulas, definitions, exam-prep, syllabus, case-study, quotes, diagrams, q-and-a, book-notes, project-ideas, cheatsheet, feedback, and resources. The AI chatbot may additionally create course-specific tags; other custom tags are not supported.
- User-created lists that may contain mixed item types. An item may belong to at most one list.
- A unified inbox and a Today/Upcoming view for actionable items.
- Tasks may have an optional due date/time and can be marked complete.
- Appointment reminders use the device-local timezone, a specific date and time, custom lead intervals from 5 minutes to 30 days, and browser notifications, including background delivery where supported.

Out of scope:

- A comprehensive productivity suite with complex project-management workflows.
- Multi-student or shared-workspace capabilities.

The page, component, persistence, and delivery design is in the [Django and SQLite architecture companion](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md).

## Functional requirements

- **E01-FR-01 — Unified capture:** A student can enter a note, task, or reminder through one capture entry point, have a deterministic type preselected, and find it in the inbox. The student may save the preselected type without another confirmation step. Verify by capturing each type through the same entry point and confirming the selected or preselected type and item appear in the inbox.
- **E01-FR-02 — Correctable type suggestion:** The app preselects whether captured content is a note, task, or reminder, and the student can change the suggestion before saving. Verify that a change is reflected in the saved item and that saving the preselection does not require a separate confirmation action.
- **E01-FR-03 — Today and Upcoming:** The student can see actionable items that need attention now and next; tasks may have an optional due date/time and can be marked complete. Verify that current and upcoming dated items appear in the appropriate view and task completion is saved.
- **E01-FR-04 — Appointment timing:** The student can enter an appointment date/time in the device-local timezone and a custom notification lead interval from 5 minutes to 30 days. Verify that the reminder retains the selected appointment and interval and rejects values outside that range.
- **E01-FR-05 — Browser reminder:** In a supported browser/OS configuration, while the host is awake and connected, the reminder worker is running, notification permission is granted, and the subscription is valid, the student receives a browser notification no later than one minute after the selected notification time. If the host is asleep or offline when a reminder is due, the app marks it missed and shows that state when next opened rather than sending a stale notification; if the subscription expires, the app keeps the reminder visible and asks the student to re-enable notifications.
- **E01-FR-06 — Tag items:** A student can apply multiple predefined tags to a note, task, or reminder, and the AI chatbot can create and apply course-specific tags; saved tags are shown on the item. Verify that every selected or created tag is saved and shown.
- **E01-FR-07 — Filter by tag:** A student can filter items by one or more predefined or course-specific tags and see matching items. When multiple tags are selected, the result includes an item when it matches at least one selected tag (OR matching). Verify that the results match the selected-tag rule.
- **E01-FR-08 — Organize with lists:** A student can create a list and group notes, reminders, or tasks in it. A list may contain mixed item types, and an item may belong to at most one user-created list. Verify that mixed-type grouping works, the item appears in only its selected list, and no second-list membership is possible.
## Success measures

| Measure | Target | Verification |
|---|---|---|
| Quick-capture duration | Median of 5 seconds or less in a student capture test | Measure from the test prompt to the captured item appearing in the inbox. The test protocol is an assumption and should be confirmed before the test. |
| Reminder lateness | No more than 1 minute after the selected notification time while delivery prerequisites remain available | Compare the scheduled notification time with the observed browser notification time on each supported configuration, with the host awake, worker running, network available, permission granted, and subscription valid. This is an acceptance target, not a guarantee during OS or push-service delays. |
| Chatbot parsing accuracy | Initial aspiration: at least 98% correct task titles, task due dates, and reminder appointment dates/times | Validate with a representative request set on a device with 4–8 GB of RAM before treating as a release threshold. |
| Chatbot response time | Initial aspiration: median under 5 seconds for ordinary requests | Validate on a representative device with 4–8 GB of RAM before treating as a release threshold. |
| Chatbot unauthorized mutations | Zero | Verify chatbot creations, edits, tag/list changes, reminder cancellations, and deletions follow their confirmation rules; if exactly one task matches, the chatbot may complete it immediately after the student's explicit request. |

## Constraints

- Quick capture accepts content before the final type is stored; the app may preselect Note, Task, or Reminder, and the student may save or correct that value before saving. Correcting or accepting the type does not require completing a multi-field form.
- The prototype is for one local student; multi-student data separation is not part of this epic.
- The chatbot's AI model and conversation history remain local; no cloud AI provider receives user content.
- The chatbot targets low-end devices with 4–8 GB of RAM; local-model quality and response-time thresholds remain provisional until feasibility is measured.
- Notification support for this prototype is current stable desktop Chrome, Edge, and Firefox on Windows 11. The tested background case is a non-foreground browser tab; a fully closed browser and other browser/OS combinations are not supported acceptance configurations.
- The notification channel is browser push; delivery depends on browser and operating-system support, permission, network access, and an active subscription.
- Notes, tasks, and reminders support the predefined tag catalog and multiple tags; the AI chatbot may create course-specific tags, but no other custom tags are supported. Tag filtering uses OR matching across selected tags.
- User-created lists may mix item types, but each item may belong to at most one list.

## Notification failure behavior

- When the host is asleep or offline at the selected notification time, the reminder remains visible and is marked missed when the app or reminder worker next runs. Do not send a stale push notification after reconnect.
- When a push service reports that a subscription has expired, disable that subscription, mark the due reminder missed, and show a clear prompt to re-enable notifications. Keep the reminder visible; do not silently delete it.
- If notifications are unsupported or permission is denied, keep the in-app reminder visible and explain that browser notifications are unavailable.

## Assumptions

- The 5-second measure starts when the student receives a capture prompt and ends when the captured item appears in the inbox. This operationalizes the user's selected target without changing it.

## Open questions

- Product questions E01-OQ-01 through E01-OQ-03 remain settled in the [epic ticket](../epic-student-notes-todos.md); architecture questions E01-OQ-04 through E01-OQ-08 remain resolved in the [architecture companion](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md#invariants-and-decisions).
- No open product or architecture questions remain for E01-OQ-09 through E01-OQ-14; these decisions are settled in this PRD and supersede the prior placeholders.
- The chatbot's detailed product contract is in the [local AI chatbot epic PRD](../tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md).
