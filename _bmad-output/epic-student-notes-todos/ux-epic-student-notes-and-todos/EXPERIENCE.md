---
title: "Student notes and todos — experience contract"
status: final
updated: "2026-12-04"
sources:
  - ../epic-student-notes-todos.md
  - ../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
  - ../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
companions:
  - DESIGN.md
---

# Student notes and todos — Experience

## Foundation

Responsive, local single-student web app using Django-rendered pages. No login is required. The core promise is fast capture followed by dependable retrieval and action—not guaranteed push delivery. Keep students' content on the local app; no external classification is introduced. The app has no inherited UX design system; [DESIGN.md](./DESIGN.md) is an observed, provisional baseline.

The protagonist is the student role from the epic; no individual persona name or demographics were supplied. **Spines win on conflict:** this EXPERIENCE.md governs behavior; DESIGN.md governs only the current, provisional visual baseline.

## Information Architecture

| Surface | Reached from | Purpose |
|---|---|---|
| Today and Upcoming | App open / main navigation | Quick capture and active actionable items |
| Inbox | Main navigation | All captured notes, tasks, and reminders |
| Edit item | Item's Edit action | Correct type and configure optional timing |
| Notification settings | Main navigation | Enable/disable browser notifications and explain availability |

Quick capture appears on Today and Inbox. See [the epic UX map](./ux-epic-student-notes-and-todos.md#screens-and-ia).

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
| Quick capture | Today and Inbox | Accept content before type/timing; submit to the shared capture path. Keep errors beside the field and the text recoverable. |
| Type suggestion | Saved item / edit | Display the deterministic suggestion and allow correction; never make suggestion confirmation a prerequisite for capture. |
| Item row | Inbox and Today/Upcoming | Show content, kind, and relevant date/state. Keep edit and delete available; task completion is an explicit action. |
| Reminder timing | Edit reminder | Show appointment in device-local time and lead bounds; update one schedule idempotently. |
| Task timing | Edit task | Due date/time is optional; blank remains a valid choice. |
| Notification status | Settings | Separate permission/subscription state from the explicit Enable/Disable actions; report errors without implying success. |

## State Patterns

| Surface | Cold load / pending | Empty | Focus | Error / recovery | Offline / permission |
|---|---|---|---|---|---|
| Today and Upcoming | Render the server page directly; no fake page spinner | Explain which actionable section is empty; keep capture visible | Reading order: capture → Today → Upcoming; visible focus | Capture and completion errors remain explicit; do not remove a task before save succeeds | If the local app is unavailable, no offline page is promised; missed reminder is shown on next run, without stale push |
| Inbox | Render server page directly | “Nothing in your inbox yet. Capture something above.” | Capture precedes item rows; actions are keyboard reachable | Preserve capture text on validation/save failure; link errors to their field | Reminders stay visible when push is unavailable; stale payloads are suppressed |
| Edit item | Load saved values; show pending feedback only during save | Not applicable | Body → type → conditional task/reminder fields → Save → Cancel | Preserve values and existing valid schedule on invalid edit; state clearly if save fails | If the local app is unavailable, do not claim changes saved; missed schedule state appears when app/worker resumes |
| Notification settings | Load status; while requesting permission/subscription, announce progress and prevent duplicate submits | Not applicable | Status → Enable → Disable; errors announced without moving focus | Show explicit permission, subscription, or network error; offer retry/re-enable where possible | Denied/unsupported/expired states explain that reminders remain in-app; expired subscriptions are not described as active |

Across surfaces, keep errors associated with their controls and announce status changes. Django route changes are synchronous server renders; do not invent a loading skeleton. The notification permission/subscription action is asynchronous and needs a pending state.

The notification lead accepts 5 minutes through 30 days inclusive. Appointment edits update the sole schedule and reset attempts; if the calculated send time is past, the state is missed. A completed task leaves active Today/Upcoming but remains saved in the Inbox.

## Interaction Primitives

- Keep capture independent from type and appointment details.
- Request notification permission only after the student chooses Enable.
- Show appointment and due times in the device-local timezone.
- Preserve keyboard operation and a visible focus path for every action.
- Respect native browser text entry and selection; avoid hover-only actions.
- Do not use modal stacks or animated urgency for routine capture and scheduling.

## Accessibility Floor

Controls have programmatic labels and keyboard operation; focus is visible and follows content order. Validation, save, permission, and missed-state changes are announced without moving focus unexpectedly. Maintain readable text/background contrast and flexible content wrapping at mobile widths. A formal WCAG conformance claim or numeric contrast target has not been requested.

## Responsive & Platform

The current app is a responsive web app. On narrow screens, stack navigation and item actions, keep controls usable without horizontal scrolling, and preserve the same route/content hierarchy. The current CSS switches layout at 600px; whether to retain that breakpoint or refine it remains open.

## Inspiration & Anti-patterns

The user chose lo-fi wireframes first and provided no visual reference. The current stylesheet is an implementation baseline only. Avoid committing to a new brand aesthetic until the user reacts to concrete options.

Reject: mandatory item type before capture; appointment fields in the initial capture form; false notification guarantees; hidden missed reminders; accidental duplicate schedules; destructive actions styled like primary actions.

## Key Flows

### Capture and find (student role)

1. The student opens Today or Inbox and enters a thought in Quick capture without preselecting a type or filling reminder timing.
2. They submit; the app saves the item and makes it findable in Inbox with its deterministic type suggestion visible.
3. If the suggestion is wrong, they change the type and save; the final type remains visible on reopening.

**Climax:** the thought is safely captured and the saved type is visible.  
**Recovery:** invalid content remains available for correction; an uncertain suggestion never blocks capture.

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
