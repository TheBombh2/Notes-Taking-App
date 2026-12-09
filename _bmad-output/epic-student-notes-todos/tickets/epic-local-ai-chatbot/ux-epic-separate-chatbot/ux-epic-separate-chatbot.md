---
title: "Local chatbot — epic UX design"
template: ux-epic
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - ../../../ux-epic-student-notes-and-todos/DESIGN.md
  - ../../../ux-epic-student-notes-and-todos/EXPERIENCE.md
  - ../../story-ask-and-retrieve-using-a-local-chatbot.md
  - ../../story-create-and-safely-manage-tasks-and-reminders.md
  - ../../story-organize-notes-tags-and-lists-in-chat.md
  - ../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
  - ../arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
companions:
  - EXPERIENCE.md
---

# Local chatbot — epic UX design

## Table of Contents

- [Context and inherited system](#context-and-inherited-system)
- [Screens and IA](#screens-and-ia)
- [Flows and journeys](#flows-and-journeys)
- [States and edge cases](#states-and-edge-cases)
- [Component and visual deltas](#component-and-visual-deltas)
- [Microcopy and accessibility](#microcopy-and-accessibility)
- [Mockups and visual references](#mockups-and-visual-references)
- [System impact and deferred](#system-impact-and-deferred)
- [Open questions](#open-questions)

## Context and inherited system

This design adds one separate, responsive Chat page to the existing student app. It inherits the parent [Study Ledger design system](../../../ux-epic-student-notes-and-todos/DESIGN.md) and its behavioral [experience contract](../../../ux-epic-student-notes-and-todos/EXPERIENCE.md); no child `DESIGN.md` or new visual tokens are introduced. The warm paper canvas, serif headings, practical sans-serif controls, dark ink actions, restrained clay accent, and quiet separators remain unchanged.

The [local chatbot PRD](../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md) and [chatbot architecture](../arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md) govern local inference, the single transcript retained until cleared, retrieval from saved records, and fail-closed writes. **Story 5** owns chat, history, clearing, grounded answers, no-match, model availability, and the 4–8 GB RAM feasibility gate. **Stories 6 and 7** extend the same page with confirmed task/reminder and note/tag/list actions only after that gate; this UX does not relax their confirmation rules.

The companion [EXPERIENCE.md](./EXPERIENCE.md) is the implementation-facing contract. The prototype is illustrative; the stories, PRD, architecture, and parent design system win on conflict.

## Screens and IA

| Story | Design scope | Requirements |
|---|---|---|
| Story 5 | Separate page, local history, clear-history state, grounded retrieval and failure states | E02-FR-01, E02-FR-08 |
| Story 6 | Task/reminder proposals and safe target selection | E02-FR-02–05 |
| Story 7 | Note/tag/list proposals and safe target selection | E02-FR-06–07 |

Routes and surfaces are specified in [EXPERIENCE.md#information-architecture](./EXPERIENCE.md#information-architecture). Keep quick capture, Today/Upcoming, Inbox, and Lists reachable when inference is unavailable.

## Flows and journeys

The ask/retrieve, clear-history, task/reminder, and organization journeys—including their climax and recovery beats—are specified in [EXPERIENCE.md#key-flows](./EXPERIENCE.md#key-flows).

## States and edge cases

Empty, restored, pending, answer, no-match, failure, clear, confirmation, stale-target, focus, and offline/permission behavior is defined in [EXPERIENCE.md#state-patterns](./EXPERIENCE.md#state-patterns).

## Component and visual deltas

The page inherits parent Study Ledger tokens read-only; it introduces no child `DESIGN.md` or new global component. Chat-specific behavior and visual deltas are in [EXPERIENCE.md#component-patterns](./EXPERIENCE.md#component-patterns).

## Microcopy and accessibility

Recommended wording and accessibility behavior are in [EXPERIENCE.md#voice-and-tone](./EXPERIENCE.md#voice-and-tone) and [EXPERIENCE.md#accessibility-floor](./EXPERIENCE.md#accessibility-floor).

## Mockups and visual references

- [Interactive chatbot page prototype](./mockups/chatbot-page.html) — Study Ledger page layout with switchable restored-history, pending, grounded-answer, no-match, model-unavailable, Story 6 task-preview, Story 7 tag-preview, and clear-history states. Desktop/phone preview controls are tooling, not product UI.
- Parent [DESIGN.md](../../../ux-epic-student-notes-and-todos/DESIGN.md) — visual tokens and brand rules inherited read-only.

## System impact and deferred

No global token, component-library, or parent design-system change is needed. Add Chat as a local destination in the existing navigation, and keep inference/history controls within that page. Story 5's representative-device feasibility result remains a product gate before Stories 6 and 7; provisional latency or parsing aspirations are not presented as user-facing guarantees.

## Open questions

- **Clear-history confirmation:** The prototype uses an explicit confirmation before destructive clearing. `[ASSUMPTION: this extra confirmation is preferred even though the story requires a clear-history action but does not mandate a confirmation step.]` Owner: product; revisit before implementation if one-step clearing is preferred.
