---
id: 4
type: story
title: "Organize items with tags and lists"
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
covers: [R5, R6, R7]
after: [3]
refined: true
hitl: false
risk: medium
---

# Organize items with tags and lists

## Description

Students can apply predefined tags to notes, tasks, and reminders, then filter the inbox by one or more tags. The local AI chatbot may additionally create and apply course-specific tags. Students can create mixed-type lists and assign each item to at most one list.

## Requirements

1. **Tag any item type** (R5 / E01-FR-06)
   **Given** a saved note, task, or reminder
   **When** the student chooses zero or more tags from the predefined catalog in Edit and saves
   **Then** the selected tags are saved and shown on the item
   **And** clearing the selection removes its tags without changing its type, due time, or reminder schedule

2. **Filter by one or more tags** (R6 / E01-FR-07)
   **Given** the inbox contains items with saved tags
   **When** the student selects one or more tag filters
   **Then** each matching item appears once if it has any selected tag
   **And** clearing all filters restores the full inbox

3. **Organize mixed items in one list** (R7 / E01-FR-08)
   **Given** the student has saved notes, tasks, or reminders
   **When** they create the list and assign notes, tasks, or reminders to it from Edit
   **Then** the list is saved and shows its assigned items regardless of type
   **And** each item belongs to no more than one list; changing or clearing the selection replaces or removes its membership

4. **Recover from organization save errors** (R5, R7 / E01-FR-06, E01-FR-08)
   **Given** saving tag or list changes fails validation or persistence
   **When** the student saves the item
   **Then** the existing saved associations remain unchanged, the attempted selections remain available for retry, and an explicit error is shown

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Constraints
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-06, E01-FR-07, and E01-FR-08
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Persistence model; Organization; AD-7–AD-8
- design — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#component-patterns
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#interaction-primitives
- experience — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md#key-flows
- wireframe — _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html

## Boundaries

- Must not change: the predefined tag catalog remains fixed and uneditable; only the AI chatbot may create course-specific tags, and other custom tags remain unsupported.
- Must not change: tag or list changes do not alter an item's type, due date, or reminder schedule.

## Notes

- Note: Risk rationale: medium because incorrect tags or list membership can make saved items difficult to find.
