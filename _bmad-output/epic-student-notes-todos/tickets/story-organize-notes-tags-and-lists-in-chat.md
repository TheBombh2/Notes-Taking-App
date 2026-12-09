---
id: 7
type: story
title: "Organize notes, tags, and lists in chat"
parent: epic-student-notes-todos
covers: [R8]
after: [5, 6]
refined: true
hitl: false
risk: medium
---

# Organize notes, tags, and lists in chat

## Description

Students can create and search notes, apply predefined or course-specific tags, create lists, and assign or remove items from lists through the local chatbot with confirmation before writes.

## Requirements

1. **Create and search notes** (R8 / E02-FR-07)
   **Given** the student asks the chatbot to create or find a note
   **When** the chatbot identifies a valid note action
   **Then** creation waits for an explicit summary confirmation and search returns matching saved notes
   **And** no note write occurs for an ambiguous or incomplete request

2. **Apply allowed tags** (R8 / E02-FR-06)
   **Given** the student asks to apply a tag to a note, task, or reminder
   **When** the target is identified
   **Then** the student chooses from or approves a predefined tag or an explicitly course-specific tag
   **And** the chatbot confirms the change before saving and does not create another custom-tag category

3. **Manage lists safely** (R8 / E02-FR-07)
   **Given** the student asks to create a list or change item membership
   **When** multiple target items match or a list write is proposed
   **Then** the chatbot asks for clarification or shows numbered choices and summarizes the write
   **And** the change saves only after confirmation and keeps each item in no more than one list

4. **Prevent unauthorized organization writes** (R8 / E02-FR-06, E02-FR-07)
   **Given** a chatbot organization response is incomplete or invalid
   **When** the app receives it
   **Then** no note, tag, list, or membership change is inferred or performed
   **And** verification records zero unauthorized organization mutations

## Boundaries

- Must not change: list renaming and list deletion are out of scope.
- Must not change: predefined tags remain fixed and only course-specific tags may be created by the chatbot.
- Must not change: existing mixed-item and at-most-one-list membership rules apply.

## Notes

- Risk rationale: medium because incorrect tag or list mutations make saved items harder to find.

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-06, E01-FR-07, and E01-FR-08
- chatbot-prd — _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-06 and E02-FR-07; Chunky story slice map
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Organization; Persistence model; AD-7–AD-8
