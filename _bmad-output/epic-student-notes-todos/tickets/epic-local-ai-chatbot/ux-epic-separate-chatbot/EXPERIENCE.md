---
title: "Local chatbot — experience contract"
status: final
updated: "2026-12-09"
sources:
  - ../../../ux-epic-student-notes-and-todos/DESIGN.md
  - ../../../ux-epic-student-notes-and-todos/EXPERIENCE.md
  - ../../story-ask-and-retrieve-using-a-local-chatbot.md
  - ../../story-create-and-safely-manage-tasks-and-reminders.md
  - ../../story-organize-notes-tags-and-lists-in-chat.md
  - ../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
  - ../arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
---

# Local chatbot — Experience

## Foundation

One separate, responsive Chat page in the existing single-student Django app. It uses a local model and stores one chronological conversation in local SQLite until the student clears it. Chat is read-only for Story 5; Stories 6 and 7 add only the confirmed writes in their tickets. Manual app flows stay available when inference is unavailable.

The parent [DESIGN.md](../../../ux-epic-student-notes-and-todos/DESIGN.md) owns visual tokens and governs this page read-only. This contract owns chatbot behavior; the [epic UX router](./ux-epic-separate-chatbot.md) summarizes its scope. The chatbot stories, PRD, and architecture win on conflict.

## Information Architecture

| Surface | Reached from | Purpose |
|---|---|---|
| Chat | Main navigation → Chat (`/chat/`) | Ask questions and resume the one local transcript |
| Clear-history confirmation | Chat header action | Explain what clearing removes and preserve saved app items |
| In-thread proposal | A valid Story 6 or 7 write request | Review one proposed change and explicitly confirm or cancel |
| In-thread choices | An ambiguous target request | Select one numbered matching item before proposing a change |

Today, Inbox, and Lists remain reachable from the existing navigation. Chat is not the only way to capture or organize app data.

## Voice and Tone

Use calm, factual language. State when the local model cannot answer, when no records match, and what will or will not be changed. Do not imply cloud processing, a successful save, or a complete answer without evidence.

| Do | Don't |
|---|---|
| “I couldn’t find any saved tasks or reminders matching that.” | “You probably have…” |
| “The local model is unavailable. Your question wasn’t sent to a cloud model.” | “We’ll try another AI.” |
| “Review this change before it is saved.” | “Done” before confirmation and persistence. |
| “Your saved notes and tasks won’t be deleted.” | “Clear everything” when only chat history is removed. |

## Component Patterns

| Component | Use | Behavioral rules |
|---|---|---|
| Chat destination | Existing main navigation | Open the separate Chat route. Keep Today, Inbox, and Lists available even when the model is down. |
| Local-model status | Chat heading | Label the runtime as available or unavailable in text. Never indicate cloud fallback. |
| Transcript | Chat page | Render one chronological local conversation, including failed turns. Returning later resumes this history. Do not present multiple named threads. |
| Composer | Bottom of transcript | Label the question field; keep the student's submitted text visible while processing and after a failure. Prevent accidental duplicate submission while one request is pending. |
| Grounded answer | Completed read-only query | Answer only from matching saved task/reminder records. Show a short “From your saved items” list with actual titles, types, and relevant dates/times. |
| No-match response | Completed query with zero matches | Explicitly report no match; never invent an item or imply the search failed. |
| Failed turn | Missing runtime, timeout, invalid output | Preserve the question and show a controlled explanation. Exclude failed turns from subsequent model context as specified by architecture. Do not retry through a remote provider or perform a write. |
| Clear history | Chat header | Open a confirmation before removing chat turns and pending proposals. Clearing does not delete or alter saved notes, tasks, reminders, tags, or lists. |
| Numbered choices | Multiple matching targets in Story 6/7 | Show current candidates in a numbered list; accept only a displayed choice and do not propose a write until the target is unambiguous. |
| Action preview | Story 6/7 write request | Show one exact deterministic proposal and explicit Confirm / Cancel controls. Confirm applies only that proposal; cancellation or invalidation performs no write. |

## State Patterns

| State | Surface | Treatment |
|---|---|---|
| First visit / empty history | Chat | Briefly explain local chat and present an empty transcript with a ready composer and example questions. |
| Restored transcript | Chat | Load the same local transcript in chronological order, including failed turns. |
| Inference pending | Chat | Keep the prompt visible, disable duplicate submission, and show “Checking your saved items locally…”; avoid a fake route-level skeleton. |
| Answer | Chat | Display the record-grounded answer and actual matching source records. |
| No match | Chat | State that no matching saved tasks/reminders were found; offer a plain prompt to adjust the wording or date. |
| Model unavailable | Chat | Show an explicit local-runtime failure, retain the failed question, and keep quick capture, Today/Upcoming, Inbox, and Lists usable. No cloud fallback and no write. |
| Invalid model output | Chat | Show an explicit unusable-response failure, retain the prompt, and do not fill missing fields or perform an action. |
| Clear-history confirmation | Dialog on Chat | Explain that turns and pending proposals will be removed but saved app items remain. Cancel preserves history; confirm clears and returns to empty history. |
| Cleared history | Chat | Show first-visit empty state. Ignore any late response tied to the deleted turn. |
| Story 6/7 clarification | Transcript | Ask for missing information, or show numbered choices for ambiguous targets. No write while clarification is incomplete. |
| Story 6/7 awaiting confirmation | Transcript | Show a deterministic summary and explicit Confirm / Cancel. A general “yes” cannot approve another or stale proposal. |
| Stale proposal | Transcript | Explain that the target changed and nothing was saved; ask the student to request a fresh proposal. |
| Offline / permission | Chat | No browser permission is required and local inference requires no cloud connection. If the local runtime/app cannot respond, use the explicit unavailable state; the parent does not promise a fully offline app page. |
| Focus | All controls | Visible focus follows reading order; answers, failures, and status changes are announced without moving focus unexpectedly. |

## Interaction Primitives

- Keep Chat as a separate destination; do not turn ordinary quick capture into an AI flow.
- Story 5 questions retrieve from saved records. A no-match result is different from a runtime failure.
- Preserve the transcript locally until explicit clearing. Clear only chat turns and unresolved chat proposals; never clear app data.
- Keep model and history local. Do not send prompts or answers to cloud AI or remote logs; do not silently substitute another provider.
- For Story 6/7, show one operation per proposal and bind Confirm/Cancel to the exact proposal. Ask for clarification when required fields or targets are uncertain.
- Use the device-local timezone for reminder proposals. Show a 15-minute lead when a reminder lead is omitted; never guess a missing appointment time.
- Completing one uniquely matched task after an explicit request is the only confirmation exception. Reminder cancellation and all other writes use their story-defined confirmation.

## Accessibility Floor

Every action and composer field has a programmatic label and keyboard operation. Focus remains visible and follows content order. Announce pending inference and completed answer/failure status in a polite live region; associate blocking errors with the affected turn. Confirmation must be operable by keyboard, and target choices must be readable as numbered options. No formal WCAG conformance claim or extra numeric contrast target is made; inherit the parent contract.

## Responsive & Platform

Use the existing responsive web navigation and a readable single-column transcript. At narrow widths, stack messages, proposal summaries, and actions without horizontal scrolling; keep the composer and all actions usable with touch and keyboard. Preserve the parent content measure and page gutters rather than adding a chatbot-specific grid.

## Key Flows

### Ask and retrieve (Story 5)

1. The student opens Chat from the app navigation; the page restores the same local transcript or shows the empty state.
2. They ask a question about saved tasks or reminders.
3. The app shows local inference progress, then answers from matching records with a short source list—or reports no matching records.
4. If the model is unavailable or its output is unusable, the failed prompt stays visible, no write occurs, and the student can move to Today, Inbox, or Lists.

**Climax:** a useful answer names the saved records that support it.  
**Recovery:** no-match and model failure remain distinct; neither fabricates information or silently calls a cloud provider.

### Clear local chat history (Story 5)

1. The student chooses “Clear history.”
2. A confirmation explains that the transcript and pending proposals will be removed, while saved app records remain.
3. Cancel returns to the unchanged transcript; confirm returns to an empty Chat.

**Climax:** chat is empty while notes, tasks, reminders, tags, and lists remain intact.  
**Recovery:** a late inference response cannot recreate a cleared turn.

### Create or manage a task/reminder (Story 6)

1. The student describes one task/reminder action.
2. The assistant asks for a missing reminder time, clarifies ambiguous fields, or presents numbered target choices as needed.
3. The student reviews a summary with the title, optional task due time, reminder appointment, 15-minute default lead when applicable, and relevant changes.
4. Confirm applies only that preview; Cancel leaves the saved data unchanged. A uniquely matched task completion requested explicitly may complete immediately.

**Climax:** the student can see the exact effect before a write.  
**Recovery:** incomplete, invalid, ambiguous, or stale proposals do not write; deletion requires explicit confirmation.

### Organize notes, tags, and lists (Story 7)

1. The student requests one note, tag, or list operation.
2. The assistant finds or clarifies the target, showing numbered choices where needed.
3. The assistant summarizes the exact note, predefined/course-specific tag, or list membership change.
4. The student confirms or cancels; list membership remains at most one list per item.

**Climax:** the student approves one clearly scoped organization change.  
**Recovery:** invalid or ambiguous output does not write; list rename/delete and unsupported custom-tag categories are not offered.

## Mockup

[Interactive chatbot page prototype](./mockups/chatbot-page.html) shows a grounded answer, restored history, pending response, no-match, unavailable-model, Story 6 task proposal, Story 7 course-tag proposal, and clear-history confirmation. Its state and viewport switches are prototype controls, not app UI.
