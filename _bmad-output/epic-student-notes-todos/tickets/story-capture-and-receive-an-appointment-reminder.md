---
id: 1
type: story
title: "Capture and receive an appointment reminder"
parent: epic-student-notes-todos
sources:
  - _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
companions:
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html
covers: [R1, R3]
after: []
refined: true
hitl: true
risk: high
---

# Capture and receive an appointment reminder

## Description

A student captures a reminder through quick capture, sets a device-local appointment and lead interval, and receives a timely browser notification in a supported configuration; this establishes the shared capture/inbox foundation for later journeys. When delivery prerequisites fail, the reminder remains available with the specified fallback; a person configures the local worker to start at logon.

## Requirements

1. **Capture a reminder into the inbox** (R1 / E01-FR-01)
   **Given** the student can access the local app without a login
   **When** they enter content containing a reminder cue in quick capture and submit it
   **Then** Reminder is suggested, the reminder is saved, and it is visible in the unified inbox without requiring a type choice or appointment fields before entering the content

2. **Save appointment timing in local time** (R3 / E01-FR-04)
   **Given** the student edits a reminder
   **When** they set an appointment date/time and a lead interval from 5 minutes through 30 days
   **Then** the saved appointment displays in device-local time and the notification time equals the appointment minus the selected lead interval
   **And** values below or above the allowed lead interval are rejected
   **And** editing the appointment or lead updates the single schedule, resets attempts, and rearms it when the new notification time is in the future, including after a prior accepted delivery
   **And** a changed schedule whose notification time is in the past is marked missed; deleting the reminder or changing it away from Reminder cancels its pending schedule
   **And** repeated unchanged submissions do not create another schedule

3. **Deliver a timely background notification** (R3 / E01-FR-05)
   **Given** current stable desktop Chrome, Edge, or Firefox on Windows 11 has the app tab in the background, the host is awake and connected, the worker is running, notification permission is granted, and the subscription is valid
   **When** a reminder reaches its calculated notification time
   **Then** the browser displays its notification no later than 60 seconds after that time, and clicking it opens the reminder
   **And** at least 99% of eligible due schedules are accepted by the push service within 60 seconds, measured from the calculated notification time to provider acceptance

4. **Keep unavailable or missed reminders visible** (R3 / E01-FR-05)
   **Given** the host is asleep or offline when a reminder is due, or its push subscription expires
   **When** the app or worker next runs
   **Then** the due reminder is marked missed, remains visible in-app, and is not sent as a stale notification
   **And** when the push service reports an expired subscription, it is disabled immediately, the due schedule is marked missed, and the student is prompted to re-enable notifications
   **Given** notifications are unsupported or permission is denied
   **When** the student opens notification settings
   **Then** the reminder remains available in-app and the unavailable notification state is explained

5. **Start the local reminder worker** (R3 / E01-FR-05)
   **Given** a person has configured Windows Task Scheduler to start the worker at logon and restart it on failure
   **When** the student logs in
   **Then** one worker runs, polls every 10 seconds, retries transient failures after 3, 6, and 12 seconds with a five-second request timeout, stops retrying 60 seconds after the notification time, and does not create duplicate workers
   **And** a permanent delivery failure or expired subscription follows the missed-reminder behavior above

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-01, E01-FR-04, and E01-FR-05
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Capture and reminder flows; Local runtime and browser constraints; AD-1–AD-5
- design — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#key-flows
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#state-patterns
- wireframe — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html

## Boundaries

- Must not change: a missed or unavailable reminder stays visible in-app; stale notifications are not sent after reconnect.
- Must not change: quick capture accepts the content before requiring type or appointment details.

## Notes

- Note: Risk rationale: high because a failure prevents timely appointment notification. High-risk extra check: restart the worker after a crash and verify an already-accepted notification is not delivered twice.
