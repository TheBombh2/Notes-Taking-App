---
id: 3
type: story
title: "Review and complete actionable items"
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
covers: [R4]
after: [1, 2]
refined: true
hitl: false
risk: medium
---

# Review and complete actionable items

## Description

Building on the captured tasks and scheduled reminders from the earlier journeys, Today/Upcoming shows current and upcoming items in the appropriate grouping. Students can set an optional due date and time on tasks and mark tasks complete, with completion saved.

## Requirements

1. **Group current and future actions** (R4 / E01-FR-03)
   **Given** the student has undated tasks, tasks due today or earlier, tasks due on a later date, and reminders with appointments today or later
   **When** they open Today/Upcoming
   **Then** undated incomplete tasks, tasks due today or earlier, and appointments scheduled today appear in Today using the device-local calendar date; later-dated tasks and appointments appear in Upcoming
   **And** completed tasks are absent from these active views

2. **Save optional task timing** (R4 / E01-FR-03)
   **Given** the student creates or edits a task
   **When** they leave its due date/time blank or set a due date/time
   **Then** either choice is accepted and a supplied due date/time is saved and displayed in the appropriate group

3. **Complete a task** (R4 / E01-FR-03)
   **Given** an incomplete task appears in Today or Upcoming
   **When** the student marks it complete and reopens the view
   **Then** its completion state remains saved and it no longer appears as an active item

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-03
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Pages and components; Persistence model; Verification outline
- design — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#state-patterns
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#key-flows
- wireframe — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html

## Boundaries

- Must not change: notes remain available in the inbox and are not treated as actionable items solely because they have a date.

## Notes

- Note: Risk rationale: medium because incorrect grouping or completion can hide active work.
