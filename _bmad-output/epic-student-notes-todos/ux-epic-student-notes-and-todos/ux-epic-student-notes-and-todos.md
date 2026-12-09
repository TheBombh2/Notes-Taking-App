---
title: "Student notes and todos — epic UX design"
template: ux-epic
status: final
created: "2026-12-04"
updated: "2026-12-09"
sources:
  - ../epic-student-notes-todos.md
  - ../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
  - ../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - ../tickets/story-capture-and-receive-an-appointment-reminder.md
  - ../tickets/story-capture-and-correct-notes-and-tasks.md
  - ../tickets/story-review-and-complete-actionable-items.md
  - ../tickets/story-organize-items-with-tags-and-lists.md
  - ../../../organizer/templates/organizer/base.html
  - ../../../organizer/templates/organizer/inbox.html
  - ../../../organizer/templates/organizer/today.html
  - ../../../organizer/templates/organizer/item_edit.html
  - ../../../organizer/templates/organizer/notification_settings.html
  - ../../../organizer/templates/organizer/partials/capture_form.html
  - ../../../organizer/templates/organizer/partials/entry_list.html
  - ../../../organizer/static/organizer/app.css
  - ../../../organizer/static/organizer/app.js
  - ../../../organizer/static/organizer/service-worker.js
companions:
  - EXPERIENCE.md
  - DESIGN.md
---

# Student notes and todos — epic UX design

## Table of Contents

- [Context and inherited system](#context-and-inherited-system)
- [Screens and IA](#screens-and-ia)
- [Flows and journeys](#flows-and-journeys)
- [States and edge cases](#states-and-edge-cases)
- [Component and visual deltas](#component-and-visual-deltas)
- [Microcopy and accessibility](#microcopy-and-accessibility)
- [Mockups and visual references](#mockups-and-visual-references)
- [System impact and deferred](#system-impact-and-deferred)
- [Open questions](#open-questions)

## Context and inherited system

This epic serves students who need one quick place to capture notes, tasks, and appointment reminders, then find the actionable items again. The settled scope is in the [epic](../epic-student-notes-todos.md), [product requirements](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md), and [architecture](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md); the four built journeys are [appointment reminders](../tickets/story-capture-and-receive-an-appointment-reminder.md), [capture and type correction](../tickets/story-capture-and-correct-notes-and-tasks.md), [Today/Upcoming](../tickets/story-review-and-complete-actionable-items.md), and [tag/list organization](../tickets/story-organize-items-with-tags-and-lists.md).

No parent UX `DESIGN.md` or `EXPERIENCE.md` was found. This run therefore defines an epic-local experience contract and visual system. The shipped Django-rendered pages currently use a simple blue/white layout, captured in [the current stylesheet](../../../organizer/static/organizer/app.css); it is implementation history, not the selected visual direction.

The user first chose **lo-fi flows and wireframes**, then selected **Study Ledger**: warm paper, quiet serif headings, practical sans-serif controls, and restrained ink-and-clay accents. No external visual reference was supplied; the direction was chosen from a comparison of the same capture and Today content in three distinct treatments.

## Screens and IA

| Surface | Route / entry | Purpose | Requirements |
|---|---|---|---|
| Today and Upcoming | `/` | Capture with a preselected, correctable type, then scan current and later actionable items | R1–R4 / E01-FR-01–05 |
| Inbox | `/inbox/` | Capture and find all items; filter by one or more tags | R1–R3 / E01-FR-01, E01-FR-02, E01-FR-05–07 |
| Edit item | `/items/<id>/edit/` | Correct type, assign tags and at most one list, and set optional task/reminder timing | R2–R4 / E01-FR-02–04, E01-FR-06, E01-FR-08 |
| Lists | `/lists/`, `/lists/<id>/` | Create and open user lists containing mixed item types; manage membership from Edit item | R1, R2 / E01-FR-08 |
| Notification settings | `/settings/notifications/` | Understand notification availability and enable/disable this browser's subscription | R3 / E01-FR-05 |

Today and Inbox share the same quick-capture entry point. The deterministic type suggestion updates with draft text until manually changed; a manual choice persists as the text changes, and clearing the draft resets it to Note. Reminder cues take precedence over task cues; ambiguous content and a date alone default to Note. One Add action saves the final selection, with no separate type-confirmation step. Appointment and task timing, tags, and list assignment stay out of quick capture so organization does not slow the initial save. The fixed tag catalog, all-type eligibility, multi-tag assignment, OR filter rule, mixed-type lists, and one-list-per-item limit follow the settled [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md#functional-requirements).

## Flows and journeys

| Journey | Route | Climax | Recovery |
|---|---|---|---|
| Capture and find (R1 / E01-FR-01; R2 / E01-FR-02) | Today or Inbox → enter text → review the preselected type → optionally change it → Add → Inbox | One save action captures the item with the selected type visible; no extra confirmation is required | Invalid capture preserves text; ambiguous content defaults to Note; an incorrect suggestion can be changed before saving |
| Tag and list organization (E01-FR-06–08) | Saved item → Edit → select zero or more tags and zero or one list → Save → Inbox filter or Lists | Saved tags remain visible; a list can contain mixed types, while each item has at most one list | Save errors preserve selections; clearing tags or choosing “No list” removes that association; multiple filter tags use OR matching |
| Appointment reminder (R3 / E01-FR-04, E01-FR-05) | Quick capture → Inbox → Edit → Notification settings if needed | The reminder shows its local appointment and chosen lead; a valid notification click returns to it | Unsupported/denied/expired delivery keeps the reminder visible with an honest explanation; missed events never send stale pushes |
| Review and complete (R4 / E01-FR-03) | Today and Upcoming → task row → Complete | The saved task leaves active views and remains completed | A failed save must be explicit; keep the task visible until completion is confirmed |

The low-fi flow board is at [`wireframes/lofi-flow-board.html`](./wireframes/lofi-flow-board.html). Its controls are illustrative only; the requirements and this document remain authoritative.

## States and edge cases

| State | Surface | UX behavior |
|---|---|---|
| Cold load | All routes | Django renders each page on navigation; avoid a fake loading screen. Reserve loading feedback for an in-progress form submission or browser permission/subscription request. |
| Empty | Today, Upcoming, Inbox, Lists | State what is empty and keep capture visible on Today/Inbox. Distinguish an empty Inbox from a tag filter with no matches and an empty list. |
| Validation error | Capture, Edit, Create list | Keep entered content and selections, identify the field, explain the correction, and preserve the existing valid reminder schedule. |
| Save/registration error | Capture, Edit, Lists, Notifications | State that the change did not save; do not show a success-shaped fallback. Retain safe field values and offer a retry. |
| Tag filtering | Inbox | Show items matching any selected tag (OR); clearing the selection restores the unfiltered inbox. Announce changed result counts and show a distinct no-match state. |
| List membership | Edit item, Lists | A saved item shows its selected list. The single-select list control offers “No list” or one existing list, preventing multiple-list membership. |
| Permission denied / unsupported | Notifications | Explain that browser delivery is unavailable; reminders remain available in-app. Do not repeatedly prompt. |
| Expired subscription | Notifications and affected reminder | Explain that the subscription needs re-enabling; the reminder stays visible and is marked missed. |
| Offline or asleep host | Reminder | On next app/worker run, show missed state in-app; never send a stale push after reconnect. |
| Focus | All routes | Keep logical keyboard order and visible focus; status and validation changes must be announced. |
| Stale push | Service worker | Suppress expired payloads without changing the saved in-app reminder's visibility. |

An unchanged reminder edit is idempotent. A changed schedule recalculates its notification time; a past time is marked missed. The 5-minute and 30-day lead bounds are inclusive. These behaviors are settled by the story and architecture, not new design decisions.

## Component and visual deltas

Keep Quick capture the dominant, low-friction entry point on Today and Inbox. Its type control displays the deterministic suggestion before submission; leaving it unchanged saves that type, while choosing another type corrects it in the same form. Item rows show type, relevant timing/state, saved tag chips, and list membership where present; Edit remains available and destructive Delete does not compete with capture or completion. Inbox tag filters accept multiple catalog tags and match any selected tag. Edit provides multi-tag assignment and a single list selector; Lists remains a main-navigation destination for creating and viewing mixed-type lists. Edit conditionally reveals task due or reminder appointment/lead fields. Notification settings separate current status from explicit Enable/Disable actions.

Apply Study Ledger from the companion [DESIGN.md](./DESIGN.md): warm paper surfaces, serif headings, sans-serif controls and body copy, restrained ink actions, and quiet separators. Keep Quick capture visually primary while tags and list membership remain scannable secondary metadata. This direction changes visual treatment only; type suggestion, organization placement, filtering, and save/recovery behavior remain governed by [EXPERIENCE.md](./EXPERIENCE.md) and the PRD.

## Microcopy and accessibility

| Moment | Recommended copy |
|---|---|
| Capture prompt | “Capture a thought, task, or reminder…” |
| Type control | “Suggested type” — show the current deterministic choice; changing it is optional |
| Tag filter | “Filter by tags” — selecting more than one includes items with any selected tag |
| No tag matches | “No items match these tags. Clear filters to see your inbox.” |
| Empty list | “This list is empty. Add an item from Edit.” |
| Empty Inbox | “Nothing in your inbox yet. Capture something above.” |
| Missed reminder | Preserve the current explanation: “This reminder was missed; it remains here and no stale notification will be sent.” |
| Unsupported/denied notifications | “Browser notifications are unavailable. Your reminders remain in the inbox.” |
| Permission action | “Enable notifications” — ask only after this explicit action |

Use short, factual language. Never promise that a browser notification will arrive under unavailable host, network, permission, or subscription conditions; provider acceptance is not proof of OS display. Exact copy remains open for user approval.

Make every control keyboard reachable and programmatically labeled; associate validation errors with their fields; preserve a visible focus indicator; announce save, permission, missed-state, and filter-result changes via an appropriate live region. Tag selection and list choice must work without pointer-only interaction. Keep touch targets comfortable and maintain readable text/background contrast. Formal WCAG conformance/contrast targets were not requested and remain unclaimed.

## Mockups and visual references

- [Lo-fi flow board](./wireframes/lofi-flow-board.html) — Today, Inbox/tag filter, item edit/tag and list selection, Lists, and notification settings. Its state controls cover empty/no-match views, capture validation, missed reminder, denied permission, and pending notification setup.
- The selected Study Ledger style is documented in [DESIGN.md](./DESIGN.md); no external visual references were supplied.

## System impact and deferred

No parent UX system exists to inherit from. Keep this design scoped to the current epic. The local [DESIGN.md](./DESIGN.md) is the selected epic-level visual contract, not a parent-system proposal. Tag and list rules are settled in PRD E01-FR-06–08 and are present in the shipped UI. All four built story plans—[reminders](../tickets/story-capture-and-receive-an-appointment-reminder-plan.md), [capture/type correction](../tickets/story-capture-and-correct-notes-and-tasks-plan.md), [Today/Upcoming](../tickets/story-review-and-complete-actionable-items-plan.md), and [organization](../tickets/story-organize-items-with-tags-and-lists-plan.md)—now include scoped review criteria for any follow-up visual styling.

## Open questions

- No open interaction-placement or visual-direction decisions remain. The agreed type suggestion behavior and tag/list placement match the epic's recorded decisions and [EXPERIENCE.md](./EXPERIENCE.md).
- **Exact microcopy:** Owner: user. The copy table is proposed; revisit during the next styled-screen review if the wording needs adjustment.
- **Implementation handoff:** Owner: Product/Engineering. Follow-up visual styling should use the Study Ledger tokens and the review addenda in the four built story plans; preserve the behavior in PRD E01-FR-01–02 and E01-FR-06–08.
