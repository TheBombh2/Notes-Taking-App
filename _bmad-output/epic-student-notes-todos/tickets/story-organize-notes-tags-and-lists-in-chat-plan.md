---
title: "Organize notes, tags, and lists in chat"
type: feature
ticket: "7"
created: "2026-12-09"
status: built
baseline_revision: "5dcde7fdca550705f37db0f6197088be231a5c32"
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
review_loop_iteration: 0
lenses_ran: [quick]
context:
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/EXPERIENCE.md
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/mockups/chatbot-page.html
  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Chat can retrieve saved tasks and reminders and safely manage them, but cannot organize notes, tags, and lists conversationally.

**Approach:** Extend the existing local chat action lifecycle with closed, validated organization commands and read-only note search. Resolve targets in the app, show one exact preview, and apply confirmed changes transactionally using existing Entry, Tag, and OrganizerList records.

**Decision:** 2026-12-09 — The user approved proceeding with Story 7 while the Story 5 representative-device feasibility gate remains unresolved; report the 16-GB laptop result only as preliminary and do not claim the gate passed.

## Boundaries & Constraints

**Always:**
- Keep inference loopback-only; invalid or incomplete output performs no organization write.
- Require confirmation for note creation, tag changes, list creation, and membership changes; note search remains read-only.
- Keep predefined tags fixed; only explicitly course-specific tags may be created, with collisions never changing predefined tags.
- Resolve ambiguous entry targets with numbered choices; preserve existing tags when adding one and at-most-one-list membership.
- Preserve manual flows, existing chat/action behavior, and exact-preview/stale-target safeguards.
- Verify zero unauthorized organization mutations and amend parent AD-7 to align with course-tag scope.

**Never:**
- Do not add tag removal, list rename/deletion, additional custom-tag categories, or multi-operation proposals.
- Do not change Story 5 retrieval behavior or Story 6 task/reminder behavior beyond shared lifecycle support.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Create a note | Complete note content | Exact preview; save only after confirmation | Empty/incomplete content asks for clarification; no write |
| Search notes | Search phrase | Bounded results from saved note bodies only | No matches reported explicitly; no mutation |
| Apply a tag | Target plus predefined/course-specific tag | Numbered target choices if ambiguous; preview adds tag without replacing others | Unknown/invalid tag or stale target fails closed |
| Create or change a list | List name, entry, and requested membership | Exact preview; confirm before create/assign/remove | Duplicate name or ambiguous target asks for clarification; no write |

</frozen-after-approval>

## Code Map

- `organizer/services/chat.py` -- extend the closed mutation DTO, model instructions, `process_chat_turn`, target resolution, deterministic previews, and snapshots; use the existing `ChatAction` lifecycle rather than adding a second proposal path.
- `organizer/queries.py` -- add bounded note-only search and reuse ORM-based entry lookup patterns; existing `retrieve_chat_records` is task/reminder-only.
- `organizer/models.py`, `organizer/migrations/` -- add `Tag.scope` with existing catalog rows defaulted to `predefined`; `ChatAction` already has entry/list target fields and lifecycle state.
- `organizer/views.py`, `organizer/forms.py`, `organizer/urls.py` -- extend proposal selection/confirmation transaction handling; reuse `ListNameForm` validation and existing CSRF-protected routes.
- `organizer/templates/organizer/chat.html` -- render the existing proposal/choice states with exact Story 7 previews; preserve the existing accessible transcript and confirmation controls.
- `organizer/tests/test_chat.py`, `organizer/tests/test_chat_queries.py`, `organizer/tests/test_organization.py` -- add Story 7 validation, target, lifecycle, search, collision, rollback, and zero-unauthorized-write coverage.
- `organizer/management/commands/benchmark_chat.py`, `_bmad-output/epic-student-notes-todos/tickets/` -- extend the existing 100-prompt harness and add an organization-schema prompt set; keep non-representative results explicitly preliminary.
- `_bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md`, `_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md` -- align parent AD-7 and mark child AD-16 alignment complete.

## Tasks & Acceptance

**Execution:**
- [x] `organizer/services/chat.py`, `organizer/queries.py` -- validate one Story 7 command per turn, implement note search and server-resolved target proposals, and fail closed on invalid/incomplete output.
- [x] `organizer/models.py`, `organizer/migrations/` -- persist tag scope without reclassifying the seeded catalog.
- [x] `organizer/views.py`, `organizer/templates/organizer/chat.html` -- apply confirmed note/tag/list writes atomically, revalidate target/tag/list snapshots, and expose numbered choices and exact previews.
- [x] `organizer/tests/test_chat.py`, `organizer/tests/test_chat_queries.py`, `organizer/tests/test_organization.py` -- prove confirmation, ambiguity, search bounds, course-tag collision safety, list uniqueness, rollback, and zero unauthorized organization mutations.
- [x] `organizer/management/commands/benchmark_chat.py`, `_bmad-output/epic-student-notes-todos/tickets/story-7-benchmark-prompts.json` -- measure exact parsing for the organization schema over 100 prompts and record results with the correct device evidence label.
- [x] Parent and child architecture documents -- align AD-7 with confirmed course-specific chatbot tags and record AD-16 as adopted.

**Acceptance Criteria:**
- Given a valid note-creation request, when the student confirms its exact preview, then one note is saved; without confirmation, no note is created.
- Given a note-search request, when matches exist, then only matching saved notes are returned; with no matches, the chatbot reports no result and changes no data.
- Given a tag request, when the student approves a predefined or explicitly course-specific tag, then that allowlisted tag is added only after confirmation; unsupported custom categories change nothing.
- Given a tag or list-membership request, when the target is ambiguous, then the chatbot offers numbered server-resolved choices and writes nothing before confirmation.
- Given a course-tag slug colliding with a predefined tag, when the proposal is confirmed, then the predefined tag is neither overwritten nor reclassified.
- Given a list-creation request, when the student confirms a unique valid name, then one list is created; a duplicate name creates none.
- Given invalid output, stale targets, duplicate list names, or failed persistence, when an organization action is processed, then no unauthorized or partial organization mutation occurs.
- Given a confirmed list assignment or removal, when saved, then the item belongs to at most one list and all prior tags remain unchanged.
- Given 100 organization prompts, when the benchmark runs, then it records exact parsing outcomes and median response time; results from outside the representative 4–8-GB device class remain preliminary and do not close the feasibility gate.

## Implementation Notes

## Plan Change Log

- 2026-12-09: Marked Story 7 implementation complete after targeted and full verification. Added server-resolved candidate labels to the chat choice UI. Re-ran the 100-prompt benchmark on the 16 GB MSI laptop and retained its preliminary evidence label.

## Review Triage Log

- **medium — patch:** `organizer/services/chat.py` — A course-tag command without `tag_name` raised `KeyError` before clarification and left the turn pending. Validation now permits the missing name through to the clarification path; a focused test verifies no tag is created and the turn completes.
- **medium — patch:** `organizer/services/chat.py` — Search phrasing such as “Show me notes that mention genetics” missed dispatch and fell through to task/reminder retrieval. Search routing now recognizes note-search wording; a focused test verifies the note-search adapter is called.
- **low — patch:** `organizer/services/chat.py` — Duplicate list names reported failure without asking for a different name, contrary to the plan matrix. The action now requests clarification; the list lifecycle test verifies the clarification and no duplicate write.
- **medium — patch:** `organizer/services/chat.py` — List-move phrasing without the word “list” bypassed mutation dispatch. Movement verbs now route to the mutation adapter; the stale-membership test exercises a “Move … to …” request.

## Design Notes

Extend the existing one-action-per-turn `ChatAction` lifecycle and its CSRF routes. Keep note search read-only and use explicit allowlisted action kinds for writes. Revalidate current tags and list membership before approval so the preview cannot overwrite concurrent organization edits; create-and-apply course tags and the related entry update share one transaction.

## Verification

**Commands:**
- `python manage.py makemigrations --check --dry-run` -- expected: model and additive migration state match.
- `python manage.py test organizer.tests.test_chat organizer.tests.test_chat_queries organizer.tests.test_organization` -- expected: new organization paths pass and existing chat/manual organization behavior remains green.
- `python manage.py test organizer` -- expected: complete organizer suite remains green.
- `python manage.py check` -- expected: no Django configuration or model errors.
- `node --test organizer/tests/app.test.cjs` -- expected: existing browser behavior remains green.

**Manual checks:**
- `python manage.py benchmark_chat --prompts _bmad-output/epic-student-notes-todos/tickets/story-7-benchmark-prompts.json --device "<device>" --output _bmad-output/epic-student-notes-todos/tickets/story-7-benchmark-results.json` -- record the exact device and label; pass `--representative` only for an actual representative 4–8-GB device, since only that evidence closes the feasibility gate.
