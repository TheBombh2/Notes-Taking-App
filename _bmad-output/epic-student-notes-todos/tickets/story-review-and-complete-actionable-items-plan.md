---
title: "Review and complete actionable items"
type: feature
ticket: "3"
created: "2026-12-04"
status: built
baseline_revision: "78c97bcb937d6191285e1a4f12c3b378f7a872e9"
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The app can capture and edit entries, but the Today page currently lists only future reminder appointments and does not provide task due dates or saved completion behavior.

**Approach:** Add task timing and completion to the existing edit and list flows, then split the device-local Today/Upcoming result sets while preserving reminder and inbox behavior.

## Boundaries & Constraints

**Always:** Use the existing Django entry model and rendered-page architecture. Interpret task due dates in the browser's device-local timezone and store timezone-aware instants. Today includes undated incomplete tasks, tasks due today or earlier, and reminders with appointments today. Upcoming includes later-dated tasks and reminders. Completed tasks remain out of active views. Notes stay out of Today/Upcoming.

**Never:** Add login, cloud scheduling, separate task creation, external classification, or broad productivity workflows. Do not move reminder scheduling behavior into Story 3 or change Story 1 delivery rules. Leave Story 2 capture and type-correction behavior unchanged.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Today task | Undated task or task due today/earlier | Shown under Today and still incomplete | No due-time display for undated task |
| Upcoming task | Task due after the device-local today | Shown under Upcoming | Preserve its local date/time |
| Today reminder | Active reminder appointment today | Shown under Today | Keep existing missed/accepted state display |
| Future reminder | Active reminder appointment after today | Shown under Upcoming | Keep one row and schedule state |
| Optional task timing | Blank due date/time or supplied date/time | Blank or supplied due_at is accepted and saved | Invalid/nonexistent local task time is rejected |
| Complete task | Incomplete task in Today or Upcoming | POST marks completed_at and removes it on refresh | No effect on notes or reminders |
| Reopen completed task | Completed task with later due date | It is absent from both active sections | Completion state remains persisted |

</frozen-after-approval>

## UX Review Criteria Addendum

Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved task grouping or completion behavior.

- Review Today/Upcoming and task rows against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md) and [EXPERIENCE.md](../ux-epic-student-notes-and-todos/EXPERIENCE.md). Keep task type, due timing, completion, and reminder state distinguishable with quiet separators and readable hierarchy.
- At 390px and 1440px viewport widths, preserve the Today/Upcoming order, keyboard focus, and empty/error states without horizontal scrolling; do not make notes appear actionable or alter completion behavior.

## Code Map

- `organizer/models.py` -- reuse `Entry.due_at` and `Entry.completed_at`; no new persistence model is needed.
- `organizer/forms.py` -- add browser-local task due date/time fields and device timezone validation alongside reminder fields.
- `organizer/queries.py` -- return separate Today and Upcoming query sets for tasks and active reminders; exclude completed tasks and notes.
- `organizer/views.py` -- save task due times, complete tasks by POST, and pass separate lists to the Today template.
- `organizer/urls.py` -- add a single complete-task endpoint.
- `organizer/templates/organizer/today.html` -- render separate Today and Upcoming sections.
- `organizer/templates/organizer/partials/entry_list.html` -- show task due/completion controls and reminder or task timing appropriately.
- `organizer/templates/organizer/item_edit.html` -- expose task timing only for Task and preserve Reminder controls.
- `organizer/static/organizer/app.js` -- save the browser IANA timezone for Today/Upcoming grouping, populate and toggle local task/reminder fields, and format displayed times.
- `organizer/tests/test_schedules.py`, `organizer/tests/test_classification_capture.py` -- extend focused Django coverage for task timing, grouping, completion, and persistence.

## Tasks & Acceptance

**Execution:**
- [x] `organizer/forms.py`, `organizer/views.py`, `organizer/templates/organizer/item_edit.html`, `organizer/static/organizer/app.js` -- add optional device-local task due date/time editing while keeping reminder and kind-correction behavior.
- [x] `organizer/queries.py`, `organizer/views.py`, `organizer/templates/organizer/today.html`, `organizer/templates/organizer/partials/entry_list.html` -- add separate Today/Upcoming result sets and task/reminder row rendering.
- [x] `organizer/urls.py`, `organizer/views.py`, `organizer/templates/organizer/partials/entry_list.html` -- add POST completion that persists `completed_at` and removes the task from active views.
- [x] `organizer/tests/test_schedules.py`, `organizer/tests/test_classification_capture.py` -- cover local due-time save/blank, Today/Upcoming boundaries, note exclusion, completion persistence, and completed-task omission.

**Acceptance Criteria:**
- Given undated or overdue incomplete tasks and tasks due today plus reminders scheduled today, when Today/Upcoming is opened, then those actionable items appear in Today using the device-local calendar date.
- Given a task due after today or a reminder scheduled after today, when Today/Upcoming is opened, then it appears in Upcoming.
- Given a task is created or edited, when due date/time is blank or supplied, then the choice is accepted and the supplied local time is saved and displayed.
- Given an incomplete task appears in Today or Upcoming, when it is marked complete and the view is reopened, then completion remains saved and the task no longer appears in active views.
- Given a note is present, when Today/Upcoming is opened, then the note is not treated as actionable and does not appear.

## Implementation Notes

## Plan Change Log

## Review Triage Log

- `medium` — `patch` — Missed reminders scheduled today were excluded because the active-state list omitted `missed`; the list now retains today/upcoming reminders in missed state.
- `medium` — `patch` — Encoded IANA timezone cookie values were passed unchanged to `ZoneInfo`; the Today view now URL-decodes the cookie before calendar-boundary lookup.

## Design Notes

Reuse `Entry.due_at` and `Entry.completed_at`, which already exist in the schema. Keep device-local wall-time parsing in the edit form, following the existing reminder timezone pattern. The browser stores its IANA timezone in a cookie; the Today view uses that cookie to derive the local calendar boundary and falls back to UTC for a request without it. Query tests pass explicit UTC-aware `now` values and verify both calendar boundaries and persisted completion.

## Verification

**Commands:**
- `python manage.py test organizer.tests.test_classification_capture organizer.tests.test_schedules` -- expected: capture, edit, task due-time, grouping, completion, and schedule regressions pass.
- `python manage.py test organizer` -- expected: the full Django organizer suite passes.
- `python manage.py check` -- expected: no Django configuration or model errors.
- Verified during the Stories 1–3 pass: 30 focused Story 3 tests, 49 organizer tests, 5 browser tests, and Django checks pass; no further Story 3 gaps found.

## Code Review

### 2026-12-04
**Code review complete.** 0 decision-needed, 1 patch, 0 defer, 0 rejected.

- [x] [Review][Patch] Stale browser timezone cookie can misgroup actionable items [organizer/static/organizer/app.js:10]
