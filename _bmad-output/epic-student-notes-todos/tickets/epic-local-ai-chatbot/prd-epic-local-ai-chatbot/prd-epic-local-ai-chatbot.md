---
title: "Local AI chatbot for notes and todos"
template: prd-epic
version: 1.1.0
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - organizer/models.py
  - organizer/forms.py
  - organizer/queries.py
  - organizer/views.py
  - organizer/services/classification.py
---

# Local AI chatbot for notes and todos

## Table of Contents

- [Context](#context)
- [Journeys and flows](#journeys-and-flows)
- [Requirements](#requirements)
- [Rules, edge cases and failure modes](#rules-edge-cases-and-failure-modes)
- [Instrumentation](#instrumentation)
- [Seams](#seams)
- [Product specifics](#product-specifics)
- [Changes to the parent](#changes-to-the-parent)
- [Chunky story slice map](#chunky-story-slice-map)
- [Open questions](#open-questions)

## Context

This child epic extends the [Student notes and todos epic](../../../epic-student-notes-todos.md) with a separate local chatbot alongside quick capture. It supports natural-language task/reminder management, notes, tags and lists, plus questions about saved tasks and reminders. It inherits the single-student Django/SQLite foundation and parent contracts for device-local appointments (E01-FR-04 and E01-FR-05), predefined tags with course-specific additions (E01-FR-06), and mixed-type lists (E01-FR-08).

First-release scope includes local inference, clearable local chat history, task/reminder creation and management, note creation/search, tag actions, and list creation/membership. Cloud AI, voice, multi-user sharing, long-note summaries, and recurrence are out of scope. The target is zero unauthorized mutations; a task may be completed immediately only after an explicit request with exactly one match.

The primary outcome is correctly managing tasks and reminders. Initial aspirations are at least 98% parsing accuracy and ordinary responses under five seconds, benchmarked on a representative device with 4–8 GB of RAM. Both targets remain provisional until the local-model feasibility test; if either is missed, pause before Stories 2 and 3 and ask the user to choose a trade-off.

## Journeys and flows

### E02-UJ-1 — Create or manage a task or reminder

Situation: A student starts on the separate chatbot page to capture or manage an action.

1. The student enters a natural-language request, such as "I have to go shopping tomorrow at 4 p.m." The chatbot proposes a task titled "shopping," due tomorrow at 4 p.m. (E02-FR-02).
2. The chatbot interprets dates and times in the device-local timezone, leaves a task undated when no date is stated, asks for a reminder's specific appointment time when missing, and uses the 15-minute default lead when omitted (E02-FR-02, E02-FR-03).
3. If an edit, completion, reminder cancellation, or deletion matches multiple items, the chatbot shows a numbered list; the student chooses the intended item before it proceeds (E02-FR-04, E02-FR-05).
4. For a creation, edit, or reminder cancellation, the chatbot shows a summary of the title, date and time, lead when relevant, and applicable tags, then waits for confirmation. If exactly one task matches, the chatbot marks it complete immediately after the student's request; deletion requires explicit confirmation (E02-FR-02, E02-FR-03, E02-FR-04, E02-FR-05).
5. The app validates and saves the confirmed change, and the chatbot reports the result (E02-FR-02, E02-FR-03, E02-FR-04, E02-FR-05).

### E02-UJ-2 — Find information about saved items

Situation: A student opens the chatbot to check what is already saved.

1. The student asks about saved tasks or reminders, for example, what is due tomorrow (E02-FR-08).
2. The chatbot retrieves matching app records and presents an answer grounded in those records (E02-FR-08).
3. If there is no match, the chatbot says so instead of inventing an answer. The conversation remains in local history for later resumption, and the student can clear that history (E02-FR-01, E02-FR-08).

### E02-UJ-3 — Organize notes, tasks, and reminders

Situation: A student opens the chatbot to find or organize saved study material and action items.

1. The student asks to create or search a note, apply a tag, create a list, or change an item's list membership (E02-FR-06, E02-FR-07).
2. The chatbot uses a predefined tag or proposes a course-specific tag, identifies the target item, and shows numbered choices when multiple items match (E02-FR-06, E02-FR-07).
3. Before a write, the chatbot shows the proposed note, tag, or list change and waits for confirmation (E02-FR-06, E02-FR-07).
4. The app saves the confirmed change and the chatbot reports the result. List creation and item assignment/removal are supported; list renaming/deletion is out of scope (E02-FR-06, E02-FR-07).

## Requirements

- **E02-FR-01 — Local chatbot page:** The student can open a chatbot page separate from quick capture and use a local AI model. The chatbot retains conversation history locally and offers a way to clear it. If the model is unavailable, the app explains the failure and keeps the existing manual flows usable.
- **E02-FR-02 — Create tasks:** The student can describe a task in natural language and receive a proposed task title and optional due date/time. If no date is provided, the task remains undated. The app saves the task only after the student confirms the summary.
- **E02-FR-03 — Create reminders:** The student can describe a reminder in natural language. The chatbot asks for a specific appointment time when none is provided, interprets dates/times in the device-local timezone, uses a 15-minute lead when none is stated, and includes that lead in the confirmation summary. The reminder is saved only after confirmation.
- **E02-FR-04 — Edit existing items:** The student can ask the chatbot to edit an existing task or reminder. If several items match, the chatbot shows a numbered list and asks which item to change. Before saving, it summarizes the proposed changes and waits for confirmation.
- **E02-FR-05 — Complete, cancel, or delete items:** The student can ask the chatbot to complete a task, cancel a reminder schedule while keeping its item, or delete an item. If only one task matches, the chatbot marks it complete immediately after the student's request; ambiguous matches require selection; reminder cancellation requires confirmation; deleting any item requires explicit confirmation.
- **E02-FR-06 — Tag items:** The student can apply existing predefined tags and create course-specific tags through the chatbot. Other custom tags cannot be created. Before saving a tag change or creating a course tag, the chatbot summarizes the change and waits for user confirmation.
- **E02-FR-07 — Create notes and manage lists:** The student can create or search notes, create lists, assign items to lists, and remove items from lists. Before each write, the chatbot summarizes the change and waits for user confirmation. Renaming or deleting lists is not supported in this release.
- **E02-FR-08 — Answer questions from saved data:** The student can ask questions about saved tasks and reminders. The chatbot answers from matching app records and indicates when no matching information is available rather than inventing an answer.

The requirements above cover the three journeys: E02-UJ-1 (create/manage), E02-UJ-2 (retrieve), and E02-UJ-3 (organize).

## Rules, edge cases and failure modes

| Case | Expected behavior |
|---|---|
| Task without date | Save as an undated to-do; do not guess a deadline. |
| Reminder without time | Ask the user to provide a specific time; do not assume one. |
| Ambiguous or incomplete request | Ask a clarifying question and do not write until the needed details are clear. |
| Multiple matches for update, completion, cancellation, or deletion | Show a numbered list and ask the user to choose the target. |
| Unique completion match | Mark the task complete without an extra confirmation. |
| Delete | Require explicit confirmation. |
| Cancel reminder | Cancel the notification schedule but keep the reminder item; confirm the schedule change. |
| Omitted reminder lead | Use the existing 15-minute default and include it in the confirmation summary. |
| Invalid or unusable model response | Show an explicit error and preserve saved data; do not infer missing fields or perform a write. |
| Local model unavailable | Show an explicit error and keep the rest of the app usable. |

## Instrumentation

| Measure | Evidence and evaluation | Owner |
|---|---|---|
| Parsing accuracy | Evaluate 100 varied English prompts against expected structured intent and fields. An unambiguous prompt passes only when every expected field is exact; an ambiguous or incomplete prompt passes only when the chatbot asks for clarification and performs no write. Initial aspiration: at least 98%. | Product/Engineering (unassigned); report results from the Story 1 feasibility benchmark. |
| Response time | Record prompt-to-complete-answer time for ordinary requests on a representative low-end device. Initial aspiration: median under five seconds. | Product/Engineering (unassigned); report results from the Story 1 feasibility benchmark. |
| Unauthorized mutations | Verify that task/reminder creations and edits, note creation, tag/list changes, reminder cancellations, and deletions follow their confirmation rules, while a task with one match is completed immediately after the user's explicit request. Target: zero unauthorized mutations. | Engineering (unassigned); verify each write path in Stories 2 and 3. |

## Seams

| Other side | Contract | Owner | Availability behavior |
|---|---|---|---|
| Existing Django app and SQLite data | Chatbot actions operate on the same saved entries, tags, lists, and reminder schedules as the manual UI. | Product/Engineering (unassigned) | Existing manual app flows remain usable if chatbot inference fails. |
| Local model runtime | Interpret chat requests locally; user content and chat history do not go to a cloud AI service. | Product/Engineering (unassigned) | Show an explicit error and do not perform an unconfirmed action when the model is unavailable. |

## Product specifics

### Local AI behavior

The model used by E02-FR-01 must run locally; user content and chat history must not be sent to a cloud AI service. The app validates structured intent and fields before any write; model output alone never saves or deletes data. If inference is unavailable, the app shows an explicit error and performs no unconfirmed action.

### Device constraints and feasibility

The initial target class is devices with 4–8 GB of RAM. The current development laptop may be used for preliminary smoke tests only; the feasibility gate requires a representative device in the target class. Measure parsing accuracy and median response time before selecting a model or treating the ≥98% and under-five-second aspirations as release thresholds.

## Changes to the parent

The [parent PRD](../../../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md) adds the separate chatbot page, high-level capabilities, local-only processing and history, the low-end-device feasibility gate, and course-specific tag allowance. The [epic ticket](../../../epic-student-notes-todos.md) adds R8 and the feasibility gate; the [organization story](../../../tickets/story-organize-items-with-tags-and-lists.md) now permits chatbot-created course tags while other tags remain predefined. No sibling epic or parent contract index changed. Architecture decision AD-7 is flagged for update before implementation.

## Chunky story slice map

### Story 1 — Ask and retrieve using a local chatbot

The student opens the chatbot, asks questions about saved tasks and reminders, resumes or clears local conversation history, and receives database-grounded answers while the ordinary app remains usable if local inference is unavailable. This story tests whether a local model can meet the provisional quality and response-time targets on a device with 4–8 GB of RAM. If it cannot, pause for a product decision before Stories 2 and 3.

Delivers E02-UJ-2 and the chatbot entry and history beats from E02-UJ-1.

### Story 2 — Create and safely manage tasks and reminders

The student creates tasks and reminders from natural language, edits existing items, completes uniquely identified tasks, cancels reminder schedules, or deletes items with the defined clarifications, summaries, and confirmations.

Delivers E02-UJ-1.

### Story 3 — Organize notes, tags, and lists in chat

The student creates and searches notes, applies predefined or course-specific tags, creates lists, and assigns or removes entries from lists.

Delivers E02-UJ-3.

Stories 2 and 3 build on the local chatbot and inference foundation from Story 1.

### 100% FR Coverage Matrix

| Requirement or measure | Owning story |
|---|---|
| E02-FR-01 — Local chatbot page and history | Story 1 |
| E02-FR-02 — Create tasks | Story 2 |
| E02-FR-03 — Create reminders | Story 2 |
| E02-FR-04 — Edit existing items | Story 2 |
| E02-FR-05 — Complete, cancel, or delete items | Story 2 |
| E02-FR-06 — Tag items | Story 3 |
| E02-FR-07 — Create notes and manage lists | Story 3 |
| E02-FR-08 — Answer questions from saved data | Story 1 |
| ≥98% parsing accuracy | Story 1 feasibility benchmark; repeat against Story 2's task/reminder parser |
| Zero unauthorized mutations | Stories 2 and 3 |
| Under-five-second ordinary response time | Story 1 benchmark; recheck after Stories 2 and 3 |

Coverage: all eight FRs and all three measures are assigned; none are uncovered.

## Open questions

- **E02-OQ-1 — Low-end feasibility:** Can a local model meet the provisional parsing and median response-time targets on a representative device with 4–8 GB of RAM? The test device still needs to be selected; the current development laptop is for preliminary smoke tests only. Owner: Product/Engineering (unassigned). Resolve in Story 1 before proceeding with Stories 2 and 3; if not, return to the user to choose a trade-off. Blocks model selection and Stories 2 and 3 (E02-FR-02 through E02-FR-07).
