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
review_loop_iteration: 1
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

## UX Review Criteria Addendum

Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved capture behavior.

- Review the Today/Inbox capture form and Edit type control against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md). The suggested type remains visible before submission; it updates only while untouched, a manual choice persists as text changes, clearing resets to Note, and one Add saves the selected type.
- Keep tags and list assignment out of quick capture. At 390px and 1440px viewport widths, the selected type, Add action, validation errors, and focus state remain clear without horizontal scrolling.

## Code Map

- `organizer/services/classification.py` -- deterministic, local AD-4 classifier: reminder cues precede task cues and otherwise return Note.
- `organizer/views.py` -- captures the selected kind through `capture()` and persists edit form choices through `edit_entry`.
- `organizer/forms.py` -- supported `Entry.kind` choices and reminder-only timing validation.
- `organizer/templates/organizer/partials/capture_form.html`, `organizer/static/organizer/app.js` -- render and update the pre-save type suggestion and preserve a manual override.
- `organizer/tests/app.test.cjs` -- cover browser type suggestion updates, manual override retention, and reset behavior.
- `organizer/templates/organizer/item_edit.html` -- exposes Type and uses it to save the final kind.
- `organizer/templates/organizer/partials/entry_list.html` -- displays the saved kind after capture and reopening.
- `organizer/tests/test_classification_capture.py` -- focused capture/classifier tests to extend with correction persistence and all supported types.
- `organizer/tests/test_schedules.py` -- existing kind-change cancellation coverage; reuse rather than duplicate reminder schedule logic.

## Tasks & Acceptance

**Execution:**
- [x] `organizer/forms.py`, `organizer/templates/organizer/partials/capture_form.html`, `organizer/static/organizer/app.js` -- present the deterministic type before submission, update it as draft text changes until manually overridden, retain the override while editing text, and reset to Note when the draft is cleared.
- [x] `organizer/views.py`, `organizer/tests/test_classification_capture.py` -- validate and save the selected supported kind from the same Add submission while preserving the classifier as the initial suggestion.
- [x] `organizer/views.py`, `organizer/templates/organizer/partials/capture_form.html`, `organizer/tests/test_classification_capture.py` -- report persistence failures explicitly without success feedback and retain the body and selected type for retry.

**Acceptance Criteria:**
- Given a student edits draft text without changing the suggested type, when the text changes, then the preselected type follows the deterministic classifier; clearing the draft resets it to Note.
- Given a student manually changes the suggested type, when they edit the text and submit once, then the manual selection remains selected and is the saved kind shown in the inbox.
- Given capture validation or persistence fails, when the student submits, then an explicit error appears, the body and selected type remain available, and no success is implied or partial entry created.

## Plan Change Log

- 2026-12-04 — Quick review found the Story 2 ticket's pre-save type selection and capture-error recovery requirements missing from this plan. Added executable tasks and acceptance criteria for those requirements. Known-bad state avoided: capture always reclassifies on submission and an entry-write failure escapes as an error response. KEEP: retain the deterministic local classifier, one-action capture, existing correction persistence, and reminder schedule behavior; no uncommitted source changes from this review required reversion.
- 2026-12-04 — Implemented the pre-save selector, manual override, and retryable save failure handling. Added server-side classification when the override marker is absent and retained existing inbox entries in the failure response; added regression tests for both.

## Review Triage Log

- `medium` — corrected all three capture types now have integration coverage in `test_classification_capture.py`; the review finding is patched.
- `medium` — reminder appointment details are now hidden after a kind correction in `entry_list.html`; terminal-schedule regression coverage was added to `test_schedules.py`.
- Final quick review: no significant issues found.
- `medium` — `bad_plan` — The Story 2 ticket requires pre-save type selection and preserving a manual override, but the reviewed plan had no task or acceptance criterion for them; the current capture template posts only the body and the view always reclassifies it.
- `medium` — `bad_plan` — The Story 2 ticket requires explicit recovery when saving fails, but the reviewed plan omitted it; `Entry.objects.create()` is unhandled and the draft is not rendered back with an error.
- `medium` — code — The no-script submit path could persist the select's default Note instead of the deterministic suggestion; the form now classifies when no manual-override marker is present.
- `low` — code — The persistence-error response hid existing inbox entries; the response now reloads them and regression coverage confirms they remain visible.
- Final post-implementation quick review: no outstanding issues.

## Verification

**Commands:**
- `python -m pip install -r requirements.txt` -- expected: install the Django/Web Push project dependencies if not already installed.
- `python manage.py test organizer.tests.test_classification_capture organizer.tests.test_schedules` -- expected: capture, classifier, correction persistence, and reminder cancellation tests pass.
- `python manage.py test organizer` -- expected: the full Django organizer suite passes.
- `python manage.py check` -- expected: no Django configuration or model errors.
- `node --test organizer/tests/app.test.cjs` -- expected: capture suggestion updates, manual override retention, reset, timezone, and push setup tests pass.
- Verified: 49 organizer tests, 5 browser tests, Django system checks, and `git diff --check` all pass.

## Code Review

### 2026-12-04
**Code review complete.** 0 decision-needed, 0 patch, 0 defer, 0 rejected.

No significant issues found in the Story 2 baseline diff.

### 2026-12-04
**Post-implementation quick review complete.** The no-script classifier fallback and inbox preservation on capture-save failure were patched; no findings remain open.
