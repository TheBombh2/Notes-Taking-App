---
id: 2
type: story
title: "Capture and correct notes and tasks"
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
covers: [R1, R2]
after: [1]
refined: true
hitl: false
risk: medium
---

# Capture and correct notes and tasks

## Description

Building on the shared quick-capture and inbox foundation from the reminder journey, a student captures notes, tasks, and reminders through the same entry point, with a deterministic type preselected before saving. The student can keep or correct that selection in the same Add action, and the final type is saved.

## Requirements

1. **Preselect a type while capturing** (R1, R2 / E01-FR-01, E01-FR-02)
   **Given** the student enters or edits text through the shared quick-capture entry point
   **When** the draft changes and the student has not manually changed the type
   **Then** the deterministic suggestion updates before submission, with reminder cues taking precedence over task cues, ambiguous content defaulting to Note, and a date alone not implying Reminder, as defined by AD-4
   **And** clearing the draft resets the suggestion to Note

2. **Save or correct the preselected type** (R1, R2 / E01-FR-01, E01-FR-02)
   **Given** the student has entered content and a type is preselected
   **When** they keep the suggestion or select another supported type before choosing Add
   **Then** one submission saves the selected type and the item appears in the inbox without a separate confirmation or appointment fields
   **And** a manual selection remains selected while the draft text changes

3. **Capture all types within the target time** (R1 / E01-FR-01)
   **Given** students are prompted to capture a note, task, or reminder
   **When** each is entered through the same quick-capture entry point
   **Then** each appears in the inbox without a type choice or multi-field form before entering content
   **And** the median time from test prompt to inbox visibility is no more than five seconds

4. **Recover from capture errors** (R1, R2 / E01-FR-01, E01-FR-02)
   **Given** the capture is invalid or saving fails
   **When** the student submits the draft
   **Then** an explicit error is shown, the body and selected type remain available for correction, and the app does not imply that the item was saved

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-01 and E01-FR-02
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Django organization; Capture and reminder flows; AD-4
- design — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#component-patterns
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#key-flows
- wireframe — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html

## Boundaries

- Must not change: type suggestions remain deterministic and local; no external AI or content transfer is introduced.

## Notes

- Note: Risk rationale: medium because an incorrect type can misfile a capture, though the student can correct it.
