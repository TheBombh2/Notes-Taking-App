---
id: 6
type: story
title: "Create and safely manage tasks and reminders"
parent: epic-student-notes-todos
covers: [R8]
after: [5]
refined: true
hitl: false
risk: high
---

# Create and safely manage tasks and reminders

## Description

After the local chatbot foundation passes feasibility, students can create, edit, complete, cancel, or delete tasks and reminders through natural language with clarification, confirmation, and ambiguity handling.

## Requirements

1. **Create a task with safe confirmation** (R8 / E02-FR-02)
   **Given** the chatbot is available and the student describes a task
   **When** the chatbot proposes a title and optional due date/time
   **Then** it preserves an omitted date as undated and does not save until the student confirms the summary

2. **Create a reminder with appointment and lead** (R8 / E02-FR-03)
   **Given** the student describes a reminder
   **When** no specific appointment time or lead is stated
   **Then** the chatbot asks for the specific time and uses a 15-minute lead for confirmation
   **And** the reminder saves only after confirmation in the student's device-local timezone

3. **Clarify and edit existing items** (R8 / E02-FR-04)
   **Given** the student asks to edit a task or reminder
   **When** no item or several items match
   **Then** the chatbot asks for clarification or presents numbered choices
   **And** no edit saves until the student confirms a summary of the proposed changes

4. **Complete, cancel, or delete safely** (R8 / E02-FR-05)
   **Given** the student asks to complete, cancel, or delete an item
   **When** exactly one task is completed by an explicit student request
   **Then** that task may complete immediately
   **And** ambiguous targets require selection, reminder cancellation requires confirmation while retaining the reminder item, and deletion requires explicit confirmation

5. **Prevent unauthorized mutations** (R8 / E02-FR-02 through E02-FR-05)
   **Given** a chatbot response is incomplete, invalid, or unusable
   **When** the app receives it
   **Then** no write is inferred or performed
   **And** verification records zero unauthorized task/reminder creations, edits, completions, cancellations, or deletions

## Boundaries

- Must not change: quick-capture and manual item flows remain available and unchanged.
- Must not change: one student, local Django/SQLite storage, and existing reminder appointment/lead rules apply.
- Story 7 owns note, tag, and list writes.

## Notes

- Risk rationale: high because confirmation, ambiguity, and deletion rules prevent unintended mutations.

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-03, E01-FR-04, and E01-FR-05
- chatbot-prd — _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-02 through E02-FR-05; Chunky story slice map; Rules
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Capture and reminder flows; AD-1–AD-5
