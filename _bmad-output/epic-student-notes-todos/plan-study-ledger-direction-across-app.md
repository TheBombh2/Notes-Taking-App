---
title: 'Implement Study Ledger direction across the app'
type: feature
ticket: ''
created: '2026-12-09'
status: built
baseline_revision: '2eb2448f21f1f662810d11a79ab6f52a752bd449'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: ['quick']
review_loop_iteration: 0
context:
  - '_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md'
  - '_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md'
  - '_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The app currently uses a blue/white implementation stylesheet and needs the selected warm, restrained Study Ledger visual direction applied consistently without changing established capture, tag, list, task, or reminder behavior.

**Approach:** Replace only the presentation layer across Today, Inbox, Edit, Lists, and Notification settings, preserving server-rendered behavior and current form/control names. Use the approved Study Ledger tokens and spacing in `app.css`, add only necessary template hooks or copy, and verify that existing Django and Node behavior remains green.

## Boundaries & Constraints

**Always:** Use warm paper surfaces, serif section/headings, sans-serif body/control text, thin separators, restrained brown actions, and square/subtle rounding. Keep Quick capture visually first, organization metadata secondary, one-step capture independent from tags/lists/timing, and keyboard/focus/error states explicit. Preserve the existing capture suggestion, tag OR filtering, one-list-per-item limit, task completion, and reminder behavior.

**Never:** Move tags, list membership, or appointment fields into Quick capture. Add confirmation modals, loading skeletons, pills, shadows, gradients, or notification guarantees. Change routes, persistence models, classification, schedules, or delivery semantics as visual implementation work.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| HAPPY_PATH | Student opens Today, Inbox, Edit, Lists, or Settings | Surface shows Study Ledger styling, readable hierarchy, and unchanged controls/actions | No fake loading or success fallback |
| CAPTURE_VALIDATION | Blank or invalid capture with text/type preserved | Warm-paper form retains text/type and shows associated error copy | No visual-only reset or partial save |
| TAG_FILTER_EMPTY | Selected tags match no inbox entries | Clear filter/no-match state remains distinct and readable | Keep filter selection and clear-filter action |
| RESPONSIVE_NARROW | Mobile-width viewport | Navigation stacks, item actions stack, no horizontal overflow | Controls wrap and maintain visible focus |
| REMINDER_UNAVAILABLE | Denied/unsupported/expired notification state | Honest in-app status remains with reminders visible | No delivery success claimed |

</frozen-after-approval>

## Code Map

- `organizer/templates/organizer/base.html` -- shared shell and main navigation; add brand/name and active-state hooks only if needed for Study Ledger while retaining route URLs.
- `organizer/templates/organizer/partials/capture_form.html` -- quick-capture prominence and type suggestion label; preserve form field names and existing override behavior.
- `organizer/templates/organizer/partials/entry_list.html` -- item rows, tags, list membership, timing, completion, Edit/Delete; restyle rather than alter Django state/actions.
- `organizer/templates/organizer/today.html`, `inbox.html`, `item_edit.html`, `lists.html`, `list_detail.html`, `notification_settings.html` -- presentation surfaces and semantic sections; keep server context and POST/GET contracts unchanged.
- `organizer/static/organizer/app.css` -- replace the blue implementation theme with the final Study Ledger palette, typography, spacing, component treatments, and responsive behavior.
- `organizer/static/organizer/app.js` -- retain existing capture preview, timezone, conditional timing, and push setup logic; change markup only if existing selectors require preservation.
- `organizer/tests/test_classification_capture.py`, `test_organization.py`, `test_schedules.py`, `test_push_registration.py`, `test_dispatch.py`, `app.test.cjs`, `service_worker.test.cjs` -- existing behavior and regression verification.

## Tasks & Acceptance

**Execution:**
- [x] `organizer/static/organizer/app.css` -- Apply the Study Ledger tokens and component patterns across the shared shell and every rendered surface; keep controls keyboard-visible and mobile layouts non-scrolling.
- [x] `organizer/templates/organizer/base.html` -- Adopt the Study Ledger app name and navigation treatment, with no route or server-context changes.
- [x] `organizer/templates/organizer/partials/capture_form.html` -- Keep the existing capture form and JS selector names; align labels/copy and make capture visually dominant.
- [x] `organizer/templates/organizer/partials/entry_list.html` -- Preserve rows/actions and metadata; style tag chips rectangular, rules quiet, and destructive actions visually secondary.
- [x] `organizer/templates/organizer/{today,inbox,item_edit,lists,list_detail,notification_settings}.html` -- Add only stable section/classes or approved microcopy needed for the visual contract; preserve all forms and state.
- [x] `organizer/tests/test_classification_capture.py` and `organizer/tests/app.test.cjs` -- Add narrow rendering/DOM assertions only where a markup hook or copy change could break the established capture behavior.

**Acceptance Criteria:**
- Given any of Today, Inbox, Edit, Lists, or Notification settings, when the page is rendered, then the warm paper palette, editorial headings, practical controls, and quiet separators match Study Ledger.
- Given a student uses quick capture, tags/filtering, list assignment, task completion, or reminder editing, when they complete the flow, then behavior and persisted values remain unchanged.
- Given a narrow viewport, when the app is viewed, then navigation and item actions stack, controls remain usable, and no horizontal scrolling is introduced.
- Given notification permission or delivery is unavailable, when the status is shown, then the app gives an honest in-app state and never implies successful delivery.
- Given the Django and Node verification suite is run, when all checks pass, then existing capture, organization, scheduling, and service-worker behavior is preserved.

## Implementation Notes

- Applied the Study Ledger presentation layer across the shared shell and all content surfaces.
- Kept server routes and behavior unchanged; only templates, CSS, and notification pending-state control were adjusted.
- Added narrow-layout stacking and pending notification safeguards identified in review.

## Plan Change Log

## Review Triage Log

- medium | patch — Narrow `.actions` remained a flex row despite the responsive contract; verified in the 600px media rule and the base `.actions` flex layout, add a column direction.
- medium | patch — Notification Enable had no pending/duplicate-submit guard despite the contract; verified the async click handler had neither disabled controls nor pending status, add pending copy and re-enable controls in finally.

## Design Notes

Keep repeated markup semantics intact and centralize visual decisions in `app.css`; do not introduce a second CSS framework or new component abstraction. Reuse existing class hooks where possible, and add only page-level classes needed to express the approved layout. Preserve the existing underline capture controls and open item rows instead of wrapping them in card panels.

## Verification

**Commands:**
- `python manage.py test organizer` -- expected: all organizer Django tests pass.
- `python manage.py check` -- expected: no Django configuration or model errors.
- `node --test organizer/tests/service_worker.test.cjs organizer/tests/app.test.cjs` -- expected: all app and service-worker Node tests pass.

**Manual checks (if no CLI):**
- Open Today and Inbox at desktop and narrow widths; confirm capture leads, warm paper styling, responsive navigation, and no horizontal overflow.
- Exercise capture, Edit tags/list, Inbox OR filtering, task completion, reminder timing, and Notifications; confirm existing behavior remains visible and saved.
