---
title: "Student notes and todos — experience contract"
status: final
updated: "2026-12-09"
sources:
  - ../epic-student-notes-todos.md
  - ../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
  - ../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
companions:
  - DESIGN.md
---

# Student notes and todos — Experience

## Foundation

Responsive, local single-student web app using Django-rendered pages. No login is required. The core promise is fast capture followed by dependable retrieval and action—not guaranteed push delivery. Keep students' content on the local app; no external classification is introduced. The app has no inherited UX design system; [DESIGN.md](./DESIGN.md) is the selected epic-level Study Ledger direction.

The protagonist is the student role from the epic; no individual persona name or demographics were supplied. **Spines win on conflict:** this EXPERIENCE.md governs behavior; DESIGN.md governs visual treatment. Product decisions in the [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md) govern tags and lists; this contract maps them to screens and interactions.

## Information Architecture

| Surface | Reached from | Purpose |
|---|---|---|
| Today and Upcoming | App open / main navigation | Quick capture and active actionable items |
| Inbox | Main navigation | All captured notes, tasks, and reminders; filter by one or more tags |
| Edit item | Item's Edit action | Correct type, assign tags and at most one list, and configure optional timing |
| Lists | Main navigation | Create lists and view their mixed-type contents |
| Notification settings | Main navigation | Enable/disable browser notifications and explain availability |

Quick capture appears on Today and Inbox. Organization is available after capture in Edit item, keeping the initial save fast. See [the epic UX map](./ux-epic-student-notes-and-todos.md#screens-and-ia).

## Voice and Tone

Use plain, calm, factual language that states what happened and what the student can do next. Avoid productivity hype and notification guarantees.

| Do | Don't |
|---|---|
| “This reminder was missed; it remains here.” | “We'll notify you as soon as possible.” |
| “Notifications are not enabled.” | “You're all set” before the subscription is confirmed. |
| “Nothing in your inbox yet. Capture something above.” | “You have no data.” |

## Component Patterns

| Component | Use | Behavioral rules |
|---|---|---|
| Quick capture | Today and Inbox | Accept content, preselect its deterministic type, and save that selection with one Add action. The student may change the type before saving; do not require a separate confirmation or timing fields. Keep errors beside the field and text recoverable. |
| Type suggestion | Quick capture | Preselect Note, Task, or Reminder from the content before submission. While the type is untouched, update it as the student edits text; after a manual change, keep that choice for this draft. Clearing the draft resets to Note. Reminder cues precede task cues; ambiguous content and a date alone default to Note. A changed selection is saved as the final type. |
| Tag selector | Edit item | All three item types can have zero or more tags from the fixed PRD catalog. Preserve selected tags on save and show them on the saved item. |
| Tag filter | Inbox | Select one or more predefined tags; return items matching any selected tag (OR). Clearing filters restores all items. |
| List selector | Edit item | Choose “No list” or exactly one user-created list. Lists may contain notes, tasks, and reminders; choosing a different list moves the item rather than creating a second membership. |
| Lists | Main navigation | Create a user list and open its contents. Empty lists explain how to add a saved item through Edit. |
| Item row | Inbox, Today/Upcoming, Lists | Show content, kind, relevant date/state, saved tags, and list membership when present. Keep Edit and Delete available; task completion is an explicit action. |
| Reminder timing | Edit reminder | Show appointment in device-local time and lead bounds; update one schedule idempotently. |
| Task timing | Edit task | Due date/time is optional; blank remains a valid choice. |
| Notification status | Settings | Separate permission/subscription state from the explicit Enable/Disable actions; report errors without implying success. |

## State Patterns

| Surface | Cold load / pending | Empty | Focus | Error / recovery | Offline / permission |
|---|---|---|---|---|---|
| Today and Upcoming | Render the server page directly; no fake page spinner | Explain which actionable section is empty; keep capture and its preselected type visible | Reading order: capture → Today → Upcoming; visible focus | Capture and completion errors remain explicit; preserve body and type selection; do not remove a task before save succeeds | If the local app is unavailable, no offline page is promised; missed reminder is shown on next run, without stale push |
| Inbox | Render server page directly | “Nothing in your inbox yet. Capture something above.” A filter with no matches has a distinct clear-filter message. | Capture precedes item rows; actions are keyboard reachable | Preserve capture text and filter selection on validation/save failure; link errors to their field | Reminders stay visible when push is unavailable; stale payloads are suppressed |
| Edit item | Load saved values and tag/list choices; show pending feedback only during save | Not applicable | Body → type → tags → list → conditional task/reminder fields → Save → Cancel | Preserve body, type, tags, list, and existing valid schedule on invalid edit; state clearly if save fails | If the local app is unavailable, do not claim changes saved; missed schedule state appears when app/worker resumes |
| Lists | Render list collection/detail directly | Explain when no lists exist and when a chosen list has no items | List name → list contents → item actions; visible focus | Preserve the list name or item associations on validation/save failure; never imply unsaved membership changes | No offline list behavior is promised |
| Notification settings | Load status; while requesting permission/subscription, announce progress and prevent duplicate submits | Not applicable | Status → Enable → Disable; errors announced without moving focus | Show explicit permission, subscription, or network error; offer retry/re-enable where possible | Denied/unsupported/expired states explain that reminders remain in-app; expired subscriptions are not described as active |

Across surfaces, keep errors associated with their controls and announce save, permission, missed-state, and tag-filter result changes. Django route changes are synchronous server renders; do not invent a loading skeleton. The notification permission/subscription action is asynchronous and needs a pending state.

The notification lead accepts 5 minutes through 30 days inclusive. Appointment edits update the sole schedule and reset attempts; if the calculated send time is past, the state is missed. A completed task leaves active Today/Upcoming but remains saved in the Inbox.

## Interaction Primitives

- Keep capture independent from type and appointment details.
- Show the suggested type in the capture form before saving; one Add action saves it, and changing the type is optional rather than a confirmation step.
- Keep tags and list assignment out of initial capture. In Edit, use multi-select tags and one list choice; “No list” removes membership.
- On Inbox, filtering by multiple tags uses OR matching, and clearing the selection returns to the complete inbox.
- Request notification permission only after the student chooses Enable.
- Show appointment and due times in the device-local timezone.
- Preserve keyboard operation and a visible focus path for every action.
- Respect native browser text entry and selection; avoid hover-only actions.
- Do not use modal stacks or animated urgency for routine capture and scheduling.

## Accessibility Floor

Controls have programmatic labels and keyboard operation; focus is visible and follows content order. Validation, save, permission, and missed-state changes are announced without moving focus unexpectedly. Maintain readable text/background contrast and flexible content wrapping at mobile widths. A formal WCAG conformance claim or numeric contrast target has not been requested.

## Responsive & Platform

The current app is a responsive web app. On narrow screens, stack navigation and item actions, keep controls usable without horizontal scrolling, and preserve the same route/content hierarchy. The existing 600px breakpoint may be refined during styling; the contract requires responsive behavior, not a fixed breakpoint.

## Inspiration & Anti-patterns

The user chose lo-fi wireframes first, then selected **Study Ledger**: warm paper, quiet serif headings, practical sans-serif controls, and restrained ink-and-clay accents. See [DESIGN.md](./DESIGN.md) for the visual contract. No external reference was supplied; the current stylesheet is implementation history, not the visual baseline.

Reject: mandatory separate type confirmation; appointment, tags, or list fields in the initial capture form; false notification guarantees; hidden missed reminders; accidental duplicate schedules; destructive actions styled like primary actions.

## Key Flows

### Capture and find (student role)

1. The student opens Today or Inbox and enters a thought in Quick capture; the deterministic Note, Task, or Reminder suggestion is preselected before submission.
2. They leave the suggestion selected or change it in the same form, then choose Add once; no separate confirmation or appointment fields are required.
3. The saved item appears in Inbox with its final type visible and remains that type when reopened.

**Climax:** the item is captured with one action and its saved type is visible.
**Recovery:** invalid content and the selected type remain available for correction; ambiguous content defaults to Note and can be changed before save.

### Tag and list organization (student role)

1. From a saved item's Edit screen, the student selects any number of predefined tags and either no list or one user-created list.
2. They save once; tags and list membership appear with the item in Inbox, and list membership can be changed or cleared later.
3. From Inbox, selecting multiple tags shows items with any selected tag; clearing the filter restores all items.
4. From Lists, the student creates a list and opens it to see its assigned notes, tasks, and reminders together.

**Climax:** selected tags are saved and filterable; a mixed-type list contains the item without allowing a second list membership.
**Recovery:** on save failure, keep the prior saved associations and preserve the student's unsaved selections for retry.

### Set an appointment reminder (student role)

1. The student captures a reminder and opens Edit.
2. They set a device-local appointment date/time and choose a lead from 5 minutes to 30 days.
3. The saved schedule becomes visible; a supported notification opens the reminder when clicked.
4. If the student edits appointment or lead, one schedule is recalculated; an unchanged save does not duplicate it.

**Climax:** the selected appointment and lead are visible together, with the schedule's current state.  
**Recovery:** if delivery is unavailable, the reminder remains visible with an honest missed/unavailable explanation; no stale push is sent.

### Review actionable items (student role)

1. The student opens Today and Upcoming.
2. Undated incomplete tasks, tasks due today or earlier, and appointments today appear in Today; later-dated tasks and appointments appear in Upcoming.
3. The student completes a task; the saved task leaves the active view.

**Climax:** the task is no longer in the active queue and remains completed when revisited.  
**Recovery:** if saving fails, keep the task visible and explain that it was not completed.

### Recover from unavailable notifications (student role)

1. The student opens Notification settings and sees whether this browser is enabled, denied, unsupported, or needs renewal.
2. Permission is requested only after Enable; the pending state prevents duplicate requests.
3. On failure, the app explains the issue and keeps reminders in-app.
4. A reminder missed while the host was asleep/offline is identified on the next run; no stale push is sent after reconnect.

**Climax:** the student understands the delivery state and can still rely on the in-app reminder record.  
**Recovery:** after permission or subscription renewal, the student can explicitly enable notifications again.
