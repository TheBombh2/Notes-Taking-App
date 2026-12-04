---
title: "Student notes and todos — epic UX design"
template: ux-epic
status: final
created: "2026-12-04"
updated: "2026-12-04"
sources:
  - ../epic-student-notes-todos.md
  - ../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
  - ../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - ../tickets/story-capture-and-receive-an-appointment-reminder.md
  - ../tickets/story-capture-and-correct-notes-and-tasks.md
  - ../tickets/story-review-and-complete-actionable-items.md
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

This epic serves students who need one quick place to capture notes, tasks, and appointment reminders, then find the actionable items again. The settled scope is in the [epic](../epic-student-notes-todos.md), [product requirements](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md), and [architecture](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md); the three built journeys are [appointment reminders](../tickets/story-capture-and-receive-an-appointment-reminder.md), [capture and type correction](../tickets/story-capture-and-correct-notes-and-tasks.md), and [Today/Upcoming](../tickets/story-review-and-complete-actionable-items.md).

No parent UX `DESIGN.md` or `EXPERIENCE.md` was found. This run therefore defines a local experience contract and a compact, provisional design token reference. The shipped Django-rendered pages currently use a simple blue/white layout, captured in [the current stylesheet](../../../organizer/static/organizer/app.css); it is evidence of the implementation, not a confirmed brand direction.

The user chose to explore **lo-fi flows and wireframes first**. Visual inspiration and the final styled direction are not yet supplied.

## Screens and IA

| Surface | Route / entry | Purpose | Requirements |
|---|---|---|---|
| Today and Upcoming | `/` | Capture quickly, then scan undated/current and later actionable items | R1, R3, R4 / E01-FR-01, E01-FR-03, E01-FR-05 |
| Inbox | `/inbox/` | Capture and find notes, tasks, and reminders together | R1, R2, R3 / E01-FR-01, E01-FR-02, E01-FR-05 |
| Edit item | `/items/<id>/edit/` | Correct type; set optional task timing or reminder appointment and lead | R2, R3, R4 / E01-FR-02, E01-FR-03, E01-FR-04 |
| Notification settings | `/settings/notifications/` | Understand notification availability and enable/disable this browser's subscription | R3 / E01-FR-05 |

Today and Inbox share the same quick-capture entry point. Capture accepts text before asking for type or timing details. Reminder schedule fields belong on the edit surface, not in the initial capture form.

Tags and user-created lists (E01-FR-06 through E01-FR-08) are present in the PRD but unresolved in E01-OQ-09 through E01-OQ-13; they are deferred rather than designed into these built journeys.

## Flows and journeys

| Journey | Route | Climax | Recovery |
|---|---|---|---|
| Capture and find (R1 / E01-FR-01; R2 / E01-FR-02) | Today or Inbox → Quick capture → Inbox → Edit if correction is needed | The saved item appears in Inbox with its deterministic type visible | Invalid capture preserves text and identifies the field; an unclear suggestion never blocks capture |
| Appointment reminder (R3 / E01-FR-04, E01-FR-05) | Quick capture → Inbox → Edit → Notification settings if needed | The reminder shows its local appointment and chosen lead; a valid notification click returns to it | Unsupported/denied/expired delivery keeps the reminder visible with an honest explanation; missed events never send stale pushes |
| Review and complete (R4 / E01-FR-03) | Today and Upcoming → task row → Complete | The saved task leaves active views and remains completed | A failed save must be explicit; keep the task visible until completion is confirmed |

The low-fi flow board is at [`wireframes/lofi-flow-board.html`](./wireframes/lofi-flow-board.html). Its controls are illustrative only; the requirements and this document remain authoritative.

## States and edge cases

| State | Surface | UX behavior |
|---|---|---|
| Cold load | All routes | Django renders each page on navigation; avoid a fake loading screen. Reserve loading feedback for an in-progress form submission or browser permission/subscription request. |
| Empty | Today, Upcoming, Inbox | State what is empty, keep Quick capture visible, and do not imply that archived/completed items were deleted. |
| Validation error | Capture, Edit | Keep entered content, identify the field, explain the correction, and preserve the existing valid reminder schedule. |
| Save/registration error | Capture, Edit, Notifications | State that the change did not save; do not show a success-shaped fallback. Retain safe field values and offer a retry. |
| Permission denied / unsupported | Notifications | Explain that browser delivery is unavailable; reminders remain available in-app. Do not repeatedly prompt. |
| Expired subscription | Notifications and affected reminder | Explain that the subscription needs re-enabling; the reminder stays visible and is marked missed. |
| Offline or asleep host | Reminder | On next app/worker run, show missed state in-app; never send a stale push after reconnect. |
| Focus | All routes | Keep logical keyboard order and visible focus; status and validation changes must be announced. |
| Stale push | Service worker | Suppress expired payloads without changing the saved in-app reminder's visibility. |

An unchanged reminder edit is idempotent. A changed schedule recalculates its notification time; a past time is marked missed. The 5-minute and 30-day lead bounds are inclusive. These behaviors are settled by the story and architecture, not new design decisions.

## Component and visual deltas

Keep the current four-surface map and its shared navigation. Quick capture should remain the dominant, low-friction entry point on Today and Inbox. Item rows should visibly distinguish type and timing while keeping Edit available; destructive Delete should not visually compete with the primary capture or completion actions. Edit conditionally reveals task due fields or reminder appointment/lead fields, with the type selector remaining the correction control. Notification settings separate current status from explicit Enable/Disable actions.

The lo-fi board preserves these concepts while leaving a new visual direction undecided. The companion [DESIGN.md](./DESIGN.md) records current CSS tokens as a provisional baseline only; it is not authorization to redesign the brand.

## Microcopy and accessibility

| Moment | Recommended copy |
|---|---|
| Capture prompt | “Capture a thought, task, or reminder…” |
| Empty Inbox | “Nothing in your inbox yet. Capture something above.” |
| Missed reminder | Preserve the current explanation: “This reminder was missed; it remains here and no stale notification will be sent.” |
| Unsupported/denied notifications | “Browser notifications are unavailable. Your reminders remain in the inbox.” |
| Permission action | “Enable notifications” — ask only after this explicit action |

Use short, factual language. Never promise that a browser notification will arrive under unavailable host, network, permission, or subscription conditions; provider acceptance is not proof of OS display. Exact copy remains open for user approval.

Make every control keyboard reachable and programmatically labeled; associate validation errors with their fields; preserve a visible focus indicator; announce save, permission, and missed-state changes via an appropriate live region. Keep touch targets comfortable and maintain readable text/background contrast. Formal WCAG conformance/contrast targets were not requested and remain unclaimed.

## Mockups and visual references

- [Lo-fi flow board](./wireframes/lofi-flow-board.html) — Today, Inbox, item edit, and notification settings. The verified state controls cover empty Inbox/Today, capture validation, missed reminder, denied permission, and pending notification setup.
- No external visual references have been supplied.

## System impact and deferred

No parent UX system exists to inherit from. Keep this design scoped to the current epic. The local [DESIGN.md](./DESIGN.md) is a provisional record of shipped CSS, not a parent-system proposal. PRD questions about tag eligibility and multiplicity, initial tag set, mixed-type lists, and multi-list membership (E01-OQ-09 through E01-OQ-13) remain product decisions; do not imply those controls in the current screen structure until resolved.

## Open questions

- **Visual direction:** Owner: user. No aesthetic reference was supplied; the companion DESIGN.md records shipped CSS only. Revisit before a styled refresh or new visual tokens.
- **Navigation:** Owner: user. This UX pass preserves the current page map; revisit before implementation if a broader IA change is wanted.
- **Tags and lists:** Owner: Product, per PRD. E01-OQ-09 through E01-OQ-13 remain out of the built journeys until the corresponding product questions are settled.
