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
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html
after: []
refined: true
risk: medium
status: done
---

# Student notes and todos

## Description

Give students one quick place to capture thoughts, notes, tasks, and reminders, while reducing manual sorting and making upcoming actions easier to find, with a separate local chatbot for conversational management and retrieval.

## Outcome

Students can capture and find their notes and actionable items with less sorting, and receive appointment reminders at a lead time they choose; demonstrate reminder success by verifying delivery against the selected lead time.

## Requirements

- R1: Students can capture a note, task, or reminder through one quick-capture entry point and find it in an inbox; verify each item appears there after capture. (E01-FR-01)
- R2: The app preselects a deterministic type for captured content, and students can save that suggestion or correct it before saving; verify the selected type is reflected in the saved item. (E01-FR-02)
- R3: Students can set an appointment date/time using their device-local timezone; the appointment is displayed and notification timing is calculated in that timezone. They can choose a custom lead interval from 5 minutes to 30 days and receive a browser notification no more than one minute after the selected notification time in supported configurations while the host is awake and connected, the reminder worker is running, notification permission is granted, and the subscription is valid; verify timezone handling, the saved appointment and interval, and notification timing. (E01-FR-04, E01-FR-05)
- R4: Students can see current and upcoming actionable items in a Today/Upcoming view; tasks may have an optional due date and time, and students can mark tasks complete. Verify dated items appear in the appropriate view and a task's completion state is saved. (E01-FR-03)
- R5: Students can apply multiple tags from the predefined catalog to any note, task, or reminder; the AI chatbot can additionally create and apply course-specific tags. Verify that tags persist and appear on the saved item. (E01-FR-06)
- R6: Students can filter inbox items by one or more predefined or course-specific tags, with results matching any selected tag; verify matching results and that clearing filters restores the inbox. (E01-FR-07)
- R7: Students can create lists containing mixed item types, with each item belonging to at most one list; verify list contents and the membership limit. (E01-FR-08)
- R8: Students can use a separate local AI chatbot to create/manage tasks and reminders, tag items, create/search notes, manage list membership, and ask questions about saved tasks and reminders. The chatbot retains history locally and allows it to be cleared. Verify saved actions, database-grounded answers, local-only processing, and the chatbot targets in the [child epic PRD](./tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md) as reconciled for this local prototype in `Done when` and `Notes`.

## Constraints

- C1: Quick capture must accept content before requiring type or appointment details; a suggested type is preselected and may be corrected before saving without a separate confirmation.
- C2: The prototype is local to one student's device, requires no login, and uses Django with SQLite.
- C3: Browser and background notification delivery depend on supported browser and operating-system configurations.
- C4: Tags use the fixed predefined catalog, with course-specific tags additionally creatable by the AI chatbot; tags apply to all item types and support multiple selections, and filtering multiple tags uses OR matching.
- C5: Lists may contain mixed item types, and an item may belong to at most one user-created list.

## Done when

- A student can capture notes, tasks, and reminders from the same entry point, save or correct the preselected type, and locate each in the inbox. (Timed ≤ 5-second student usability study deferred beyond this local prototype.)
- A local-model chatbot runs locally on the development laptop (16 GB RAM, CPU-only, `qwen3:1.7b`) with preliminary benchmark evidence showing median ordinary response time under 5 seconds and database-grounded retrieval/mutations. No unauthorized chatbot mutations occur; if exactly one task matches, the chatbot may complete it immediately after the student's explicit request. (Representative 4–8 GB RAM device validation and the ≥98% parsing accuracy target are deferred beyond this prototype.)
- The single-student prototype can be accessed locally without requiring login.
- An appointment displayed and calculated in the device-local timezone delivers a background-tab Web Push notification in Firefox with the local reminder worker running, backed by automated dispatch and in-app missed-reminder fallback tests. (Chrome/Edge Windows 11 push acceptance and 99%/60-second operating-period measurement are deferred beyond this prototype.)
- The Today/Upcoming view surfaces current and upcoming actionable items in the appropriate grouping; tasks can have optional due dates and times, and a task's completion state can be saved.
- A student can tag any item type from the predefined catalog, with course-specific tags creatable by the chatbot, and filter the inbox by one or more tags using OR matching.
- A student can create a mixed-type list, assign an item to no more than one list, and see saved membership.

## Boundaries

- A comprehensive productivity suite with complex project-management workflows is outside this epic.

## References

- product requirements — [Epic product requirements](./prd-epic-student-notes-todos/prd-epic-student-notes-todos.md)
- architecture — [Django and SQLite design](./arch-epic-student-notes-todos/arch-epic-student-notes-todos.md)
- UX contract — [Epic UX design](./ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md), [Experience](./ux-epic-student-notes-and-todos/EXPERIENCE.md), [Design](./ux-epic-student-notes-and-todos/DESIGN.md), and [lo-fi flow board](./ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html)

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
- Decision: 2026-12-04 — Adopted the final UX companion. Type suggestions update with draft text until manually changed, clearing the draft resets the suggestion to Note, tags and list membership are assigned in Edit, and Lists is in main navigation.
- Decision: 2026-12-04 — Reconciled the epic to the final PRD's predefined tags, tag filtering, and mixed-type lists as R5-R7 / E01-FR-06–08.
- Decision: 2026-12-04 — Approved the existing risk-first story order and added item organization after the Today/Upcoming story because these journeys share the entry, editor, and inbox code lane.
- Decision: 2026-12-09 — Approved user-created course-specific tags through the local AI chatbot; other custom tags remain out of scope.
- Decision: 2026-12-09 — Approved a separate local chatbot page alongside quick capture, with local-only inference and persistent clearable chat history. Prototype on devices with 4–8 GB of RAM first; the 98% parsing and under-five-second response aspirations remain provisional until measured.
- Decision: 2026-12-09 — Use median ordinary response time to evaluate the initial under-five-second chatbot latency aspiration.
- Decision: 2026-12-09 — The current development laptop may be used for preliminary smoke tests only; the feasibility gate requires a representative device with 4–8 GB of RAM.
- Decision: 2026-12-09 — Adopted the final local chatbot PRD's Chunky story slice map: Story 5 asks and retrieves, Story 6 creates and safely manages tasks/reminders, and Story 7 organizes notes/tags/lists. In the overall epic, Story 5 is the local-model feasibility gate and Stories 6–7 do not proceed until it reports the representative-device results.
- Decision: 2026-12-09 — Prototype scope reconciliation (Stories 5–7 chatbot): accept preliminary 16 GB laptop CPU-only benchmark evidence (`qwen3:1.7b`, median under 5s) as sufficient for this local prototype; defer representative 4–8 GB RAM device validation and the ≥98% parsing accuracy target. Supersedes E02-OQ-1 and the provisional feasibility gate in the adopted [child chatbot PRD](./tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md); this epic is authoritative for the closed prototype scope.
- Decision: 2026-12-09 — Prototype scope reconciliation (Story 1 reminders): accept verified Firefox background-tab Web Push delivery, automated dispatch/fallback tests, and worker setup as sufficient for this local prototype; defer Chrome/Edge Windows 11 push acceptance and 99%/60-second operating-period measurement.
- Decision: 2026-12-09 — Prototype scope reconciliation (Story 2 capture speed): drop/defer the timed ≤ 5-second student usability study for this local prototype; supersedes the capture-time measurement assumption above.
- Decision: 2026-12-09 — Defer the `edit_entry` cancelled-reminder re-enable edge case (`organizer/views.py:159-166`) to [deferred-work.md](./deferred-work.md) and close `epic-student-notes-todos`.
- Note: Story entries and refined story contracts are maintained under ./tickets/.
