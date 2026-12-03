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
covers: [R1, R2]
after: [1]
refined: true
hitl: false
risk: medium
---

# Capture and correct notes and tasks

## Description

Building on the shared quick-capture and inbox foundation from the reminder journey, a student captures notes, tasks, and reminders through the same entry point and finds each item in the inbox. The student can accept or correct the deterministic type suggestion, and the final type is saved.

## Requirements

1. **Suggest a type for quick capture** (R1, R2 / E01-FR-01, E01-FR-02)
   **Given** the student enters content through the shared quick-capture entry point
   **When** the content is submitted
   **Then** the entry is saved and appears in the inbox with a deterministic type suggestion
   **And** reminder cues take precedence over task cues, task cues are recognized, ambiguous content defaults to Note, and a date alone does not imply Reminder, as defined by AD-4

2. **Correct and save the suggested type** (R2 / E01-FR-02)
   **Given** an entry has a suggested type
   **When** the student changes it to another supported type
   **Then** the final type is saved and remains visible after the entry is reopened
   **And** the suggestion does not block capture

3. **Capture all types within the target time** (R1 / E01-FR-01)
   **Given** students are prompted to capture a note, task, or reminder
   **When** each is entered through the same quick-capture entry point
   **Then** each appears in the inbox without a type choice or multi-field form before entering content
   **And** the median time from test prompt to inbox visibility is no more than five seconds

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-01 and E01-FR-02
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Django organization; Capture and reminder flows; AD-4

## Boundaries

- Must not change: type suggestions remain deterministic and local; no external AI or content transfer is introduced.

## Notes

- Note: Risk rationale: medium because an incorrect type can misfile a capture, though the student can correct it.
