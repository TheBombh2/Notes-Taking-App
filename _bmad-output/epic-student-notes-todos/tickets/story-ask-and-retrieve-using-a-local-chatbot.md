---
id: 5
type: story
title: "Ask and retrieve using a local chatbot"
parent: epic-student-notes-todos
covers: [R8]
after: [4]
refined: true
hitl: true
risk: high
---

# Ask and retrieve using a local chatbot

## Description

Students can open a separate local chatbot, ask database-grounded questions about saved tasks and reminders, resume or clear local chat history, and continue using the ordinary app when local inference is unavailable. A representative 4–8 GB RAM device validates parsing and ordinary-response medians before Stories 6 and 7 proceed.

## Requirements

1. **Open local chat and preserve history** (R8 / E02-FR-01)
   **Given** the student opens the separate chatbot page
   **When** they send a request or return later
   **Then** the app uses a local model and chat history is retained locally
   **And** the student can clear that history and local-only processing is not replaced by a cloud provider

2. **Answer from saved tasks and reminders** (R8 / E02-FR-08)
   **Given** tasks and reminders are saved in the app
   **When** the student asks a question about saved tasks or reminders
   **Then** the answer is grounded in matching database records
   **And** no matching information is reported instead of inventing a result

3. **Stay usable when local inference fails** (R8 / E02-FR-01)
   **Given** the local model is unavailable or returns unusable output
   **When** the student uses the chatbot
   **Then** the app shows an explicit failure and performs no write
   **And** the ordinary quick-capture, inbox, Today/Upcoming, and organization flows remain usable

4. **Pass the representative-device feasibility gate** (R8 / E02-FR-01, E02-FR-08)
   **Given** a representative device with 4–8 GB of RAM and 100 varied English prompts
   **When** parsing accuracy and ordinary prompt-to-answer time are measured
   **Then** the run reports exact parsing results and the median ordinary response time
   **And** the initial at-least-98% parsing and under-five-second median aspirations are confirmed or revised before Stories 6 and 7 proceed

## Boundaries

- Must not change: this story does not create, edit, delete, complete, or schedule items through chat.
- Must not change: the model and chat history remain local; no chat content is sent to a cloud AI provider.
- Story 6 owns task/reminder writes and Story 7 owns note/tag/list writes.

## Notes

- Hitl: A person supplies and validates the representative 4–8 GB RAM test device and reviews the benchmark report.
- Assumption: Preliminary smoke tests on the current development laptop do not satisfy the representative-device feasibility gate.
- Assumption: The under-five-second target is measured as the median ordinary prompt-to-complete-answer time.
- Risk rationale: high because a missed feasibility gate would block the remaining local-chatbot stories or require a model or product trade-off.

## References

- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
- parent — _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
- prd — _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-01 and R8
- chatbot-prd — _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-01 and E02-FR-08; Chunky story slice map; Instrumentation
- architecture — _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Django and SQLite design; AD-7
