---
title: "Organize items with tags and lists"
type: feature
ticket: "4"
created: "2026-12-04"
status: built
baseline_revision: "8db603e6d9f23d527a04d547d3d26e640c7b7ce5"
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Saved notes, tasks, and reminders cannot yet be categorized with the predefined tag catalog or grouped into mixed-type lists. Inbox filtering and list management therefore remain unavailable.

**Approach:** Add additive Tag and OrganizerList persistence, expose organization controls in item Edit, add Inbox OR-tag filtering and mixed-type Lists routes, and cover save/recovery behavior with Django tests.

## Boundaries & Constraints

**Always:** Reuse the existing Django entry/editor architecture. Seed the complete fixed PRD catalog and expose no tag catalog CRUD. Store entry tags as many-to-many and list membership as a nullable Entry foreign key, preventing more than one list. Changing tags or list membership must not change kind, due time, or reminder schedule. Preserve failed edit selections for retry and show explicit errors.

**Never:** Add login, shared workspaces, custom tags, tag editing or deletion, list deletion, or a second productivity workflow. Do not change capture/type behavior or reminder scheduling beyond preserving existing associations.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|-----------------------------|----------------|
| Assign tags | Saved entry plus zero or more catalog tags | Entry stores and displays every selected tag | Failed save keeps prior associations and attempted tags |
| Clear tags | Saved entry with tags, empty selection | All tags are removed without changing entry fields | Failed save retains saved tags and retry selection |
| Filter inbox | One or more selected tag slugs | OR results include each matching entry once; clear returns full inbox | Invalid/unknown selections are rejected or ignored per form validation |
| Assign list | Saved entry plus one existing list or No list | Membership moves or clears in a single relation | Failed save keeps prior membership and attempted choice |
| Create list | User-supplied unique list name | Lists index/detail gains a mixed-kind list | Validation error preserves name for retry |
| Delete existing list | Not required | No list-delete control or route is added | N/A |

</frozen-after-approval>

## UX Review Criteria Addendum

Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved organization behavior.

- Review Inbox tag filters, Edit organization controls, Lists, and item metadata against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md) and [EXPERIENCE.md](../ux-epic-student-notes-and-todos/EXPERIENCE.md). Keep tags and list membership secondary to capture and item content; Lists remains in main navigation, tags/list assignment stays in Edit, and tag filters use OR matching.
- At 390px and 1440px viewport widths, keep tag choices, list selection, saved membership, and filter results readable and keyboard-operable without horizontal scrolling. Retain the single-list limit and explicit save-error recovery.

## Code Map

- `organizer/models.py` — add Tag, OrganizerList, Entry tags many-to-many, and nullable Entry.organizer_list.
- `organizer/migrations/` — create additive migration plus fixed-catalog data migration; preserve existing Entry data.
- `organizer/forms.py` — add model multiple-choice tags and list choice to EntryEditForm; add list-name validation form.
- `organizer/views.py` — bind organization edits transactionally, add list index/detail/create and Inbox tag-filter handling.
- `organizer/queries.py` — add distinct OR tag-filter query and mixed-kind list detail query.
- `organizer/urls.py` — add Lists routes and preserve existing item routes.
- `organizer/templates/organizer/` — add edit organization controls, filter UI, Lists index/detail, tag/list item metadata, and nav.
- `organizer/static/organizer/app.css` — style tags, filter controls, list surfaces, and existing mobile layout consistently.
- `organizer/tests/` — add focused Django coverage for catalog seeding, tags, OR filtering, list constraints, mixed kinds, and save failures.

## Tasks & Acceptance

**Execution:**
- [x] `organizer/models.py`, `organizer/migrations/` — add Tag, OrganizerList, Entry relations, and seed the complete PRD catalog additively.
- [x] `organizer/forms.py`, `organizer/views.py` — add tag/list edit fields and transactional replacement/clearing without touching other entry fields.
- [x] `organizer/queries.py`, `organizer/views.py`, `organizer/templates/organizer/inbox.html` — implement OR tag filtering once per entry and clear-filter behavior.
- [x] `organizer/urls.py`, `organizer/views.py`, `organizer/templates/organizer/`, `organizer/static/organizer/app.css` — add main-navigation Lists index/detail/create and mixed-kind rendering.
- [x] `organizer/tests/` — cover catalog, tag assignment/clearing, OR filtering, list replacement/clearing, mixed kinds, and persistence failures.

**Acceptance Criteria:**
- Given a saved note, task, or reminder, when the student chooses zero or more predefined tags in Edit and saves, then the selected tags persist and display on that item.
- Given tags on an item, when the student clears the selection and saves, then tags are removed and kind, due time, and reminder schedule remain unchanged.
- Given Inbox items with saved tags, when one or more tags are selected, then each matching item appears once under OR matching and clearing filters restores the full Inbox.
- Given notes, tasks, and reminders, when a list is created and items are assigned through Edit, then the list shows every assigned mixed-kind item.
- Given an item already belongs to a list, when it is assigned to another list or No list, then the previous membership is replaced or removed.
- Given tag or list persistence validation/save fails, when the student retries, then prior associations remain, attempted selections remain available, and an explicit error is shown.

## Implementation Notes

- Implemented the organization schema, edit/list workflows, Inbox filtering, and mixed-type Lists pages.
- Added a fixed catalog data migration and case-insensitive list-name uniqueness.
- Organization edits use an atomic transaction and retain attempted selections on persistence failure.
- Local SQLite database migrated successfully with `python manage.py migrate`.

## Plan Change Log

## Review Triage Log

- `medium` — `patch` — Repeated DST wall times could be reinterpreted as fold 0 during organization-only edits, changing due or reminder instants. The edit form now preserves the original aware instant when the submitted wall time matches the saved local value; a regression test covers task and reminder repeated times.

## Design Notes

Use one nullable Entry.organizer_list foreign key and one Entry.tags many-to-many relation; this directly enforces the architecture's at-most-one-list rule and no extra join table is needed. Save Entry fields and organization relations in the same transaction, so tag/set and membership updates are atomic. Reuse existing EntryEditForm and Inbox partial patterns; keep Lists server-rendered with Django forms and routes.

## Verification

**Commands:**
- `python manage.py makemigrations --check --dry-run` -- expected: no missing organization migration.
- `python manage.py test organizer.tests.test_classification_capture organizer.tests.test_schedules` -- expected: organization cases pass and existing capture/task/reminder behavior remains green.
- `python manage.py test organizer` -- expected: full Django organizer suite passes.
- `python manage.py check` -- expected: no model, route, or configuration errors.
