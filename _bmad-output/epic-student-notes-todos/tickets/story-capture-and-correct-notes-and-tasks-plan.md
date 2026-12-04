---
title: "Capture and correct notes and tasks"
type: feature
ticket: "story-capture-and-correct-notes-and-tasks"
created: "2026-12-04"
status: built
baseline_revision: "320531cee3d328655e26fc8ffcbdecd3bfa9b54c"
route: oneshot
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

**Problem:** Story 2's shared quick-capture and correction journey exists partially, but its end-to-end correction persistence and Story 2 acceptance behavior need focused verification.

**Approach:** Preserve the deterministic classifier and existing edit form; verify note/task/reminder capture through the same entry point, add correction persistence coverage for reopening an item, and correct the shared save feedback so it is accurate for every type.

## Implementation Notes

- Direct implementation is appropriate: the existing behavior is concentrated in the capture view, edit form, classifier, and one Django test module, and the change is under 100 lines.
- Added an end-to-end Django correction assertion and made edit-save feedback accurate for notes and tasks as well as reminders.
- Added inbox rendering guard and terminal-schedule regression coverage so a corrected note/task no longer shows reminder appointment details.

</frozen-after-approval>

## Code Map

- `organizer/services/classification.py` -- deterministic, local AD-4 classifier: reminder cues precede task cues and otherwise return Note.
- `organizer/views.py` -- captures with `suggest_kind()` and persists edit form choices through `edit_entry`.
- `organizer/forms.py` -- supported `Entry.kind` choices and reminder-only timing validation.
- `organizer/templates/organizer/item_edit.html` -- exposes Type and uses it to save the final kind.
- `organizer/templates/organizer/partials/entry_list.html` -- displays the saved kind after capture and reopening.
- `organizer/tests/test_classification_capture.py` -- focused capture/classifier tests to extend with correction persistence and all supported types.
- `organizer/tests/test_schedules.py` -- existing kind-change cancellation coverage; reuse rather than duplicate reminder schedule logic.

## Plan Change Log

## Review Triage Log

- `medium` — corrected all three capture types now have integration coverage in `test_classification_capture.py`; the review finding is patched.
- `medium` — reminder appointment details are now hidden after a kind correction in `entry_list.html`; terminal-schedule regression coverage was added to `test_schedules.py`.
- Final quick review: no significant issues found.

## Verification

**Commands:**
- `python -m pip install -r requirements.txt` -- expected: install the Django/Web Push project dependencies if not already installed.
- `python manage.py test organizer.tests.test_classification_capture organizer.tests.test_schedules` -- expected: capture, classifier, correction persistence, and reminder cancellation tests pass.
- `python manage.py test organizer` -- expected: the full Django organizer suite passes.
- `python manage.py check` -- expected: no Django configuration or model errors.

## Code Review

### 2026-12-04
**Code review complete.** 0 decision-needed, 0 patch, 0 defer, 0 rejected.

No significant issues found in the Story 2 baseline diff.
