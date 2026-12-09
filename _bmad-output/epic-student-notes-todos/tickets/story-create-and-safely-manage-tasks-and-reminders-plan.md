---
title: "Create and safely manage tasks and reminders"
type: feature
ticket: "6"
created: "2026-12-09"
status: built
baseline_revision: "9e009803a6786ba845bdcba624886ffab606184c"
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/EXPERIENCE.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The chatbot can answer from saved tasks and reminders but cannot safely create or manage them.

**Approach:** Extend the existing Story 5 chat transcript with validated, typed mutation proposals. Add server-owned target selection and exact-preview confirmation, reuse existing entry and reminder domain behavior, and keep every write in a transaction behind CSRF and stale-target checks.

## Boundaries & Constraints

**Always:**
- Keep inference loopback-only and use closed, validated action DTOs that never contain Entry IDs, SQL, ORM fields, or executable methods.
- Preserve the existing quick-capture and manual edit flows, local transcript lifecycle, and manual app navigation.
- Use the student's device-local timezone for task/reminder wall times, with the existing 15-minute default and 5-minute to 30-day lead bounds.
- Resolve targets only from the server database; ambiguous matches require displayed numbered choices.
- Confirm every write except explicit completion of exactly one uniquely matched task.
- Revalidate target snapshots and apply domain writes plus the proposal state in one SQLite transaction.
- Cover clarification, zero/one/many matches, replay, stale targets, rollback, cancellation, deletion, and zero unauthorized mutations.

**Never:**
- Do not implement Story 7 note/tag/list mutation behavior.
- Do not infer writes from incomplete, malformed, or unsupported model output.
- Do not allow general text such as "yes" to confirm an unrelated or stale proposal.
- Do not normalize ambiguous daylight-saving wall times or guess a missing reminder appointment.
- Do not allow reminder kind conversion or deletion through the cancellation path.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Create task | Natural-language title plus optional local due time | Exact task preview; omitted due time remains undated | Missing/invalid title or ambiguous time requires clarification; no write |
| Create reminder | Body plus specific appointment and optional lead | Preview body, local appointment, timezone, and lead | Missing time blocks the preview; default lead is 900 seconds |
| Edit existing item | One or several task/reminder matches | Clarify or show numbered choices, then exact before/after preview | No write until selection and confirmation; stale target requires fresh proposal |
| Complete task | Explicit request with unique task match | Complete that task immediately | Ambiguity requires selection; reminder targets and already-completed tasks are not completed |
| Cancel reminder | Pending/sending reminder schedule | Confirmation preview; cancel schedule and keep reminder item | Terminal/in-flight schedules get an explicit state result, never success-shaped cancellation |
| Delete item | Valid single or selected target | Explicit deletion preview and confirmation | Every deletion needs approval; rollback leaves all domain data unchanged |

**Decision:** Wait for the representative 4–8 GB Story 5 feasibility benchmark and its task/reminder parsing evidence before implementation; do not proceed with unverified release-gate assumptions.

</frozen-after-approval>

## Code Map

- `organizer/models.py` -- add the mutation proposal model and lifecycle constraints alongside `ChatTurn`; reuse `Entry`, `ReminderSchedule`, and existing choices.
- `organizer/migrations/` -- add the additive proposal migration; do not alter existing app records.
- `organizer/services/chat.py` -- extend local inference with a separate closed task/reminder mutation DTO, strict validation, target resolution, proposal formatting, and fail-closed behavior.
- `organizer/queries.py` -- reuse bounded entry/reminder lookup patterns for server-owned candidate resolution and snapshots.
- `organizer/views.py` -- add CSRF-protected selection, confirm, and cancel routes and orchestration.
- `organizer/urls.py` -- bind opaque action UUID routes to the action lifecycle.
- `organizer/templates/organizer/chat.html` -- render clarification, numbered choices, exact proposal summaries, Confirm/Cancel, and failure/stale states.
- `organizer/static/organizer/app.css`, `organizer/static/organizer/app.js` -- preserve accessible inherited UI and proposal controls.
- `organizer/forms.py`, `organizer/services/reminders.py` -- reuse timezone validation and `reconcile_schedule`/schedule invariants for proposal application.
- `organizer/tests/test_chat.py`, `organizer/tests/test_chat_queries.py` -- cover mutation lifecycle, DTO validation, ambiguity, confirmation replay, stale targets, rollback, and zero unauthorized writes.

## Tasks & Acceptance

**Execution:**
- [x] `organizer/models.py`, `organizer/migrations/` -- add `ChatAction` proposal state, target/candidate fields, immutable payload rules, and lifecycle constraints.
- [x] `organizer/services/chat.py`, `organizer/queries.py` -- validate a closed Story 6 command DTO, resolve server-owned targets, parse device-local times, and build exact previews.
- [x] `organizer/views.py`, `organizer/urls.py` -- implement CSRF-protected selection, confirm, and cancel lifecycle routes and late-turn/clear behavior.
- [x] `organizer/forms.py`, `organizer/services/reminders.py` -- reuse existing time, lead, and schedule reconciliation validation for confirmed writes.
- [x] `organizer/templates/organizer/chat.html`, `organizer/static/organizer/app.css`, `organizer/static/organizer/app.js` -- add accessible numbered-choice and proposal confirmation UI.
- [x] `organizer/tests/test_chat.py`, `organizer/tests/test_chat_queries.py` -- test all Story 6 mutation, ambiguity, confirmation, stale-state, and rollback cases.

**Acceptance Criteria:**
- Given a natural-language task, when no date is stated, then a preview leaves it undated and saves only after explicit confirmation.
- Given a reminder request without time or lead, when the preview is shown, then the specific time is requested and the omitted lead is shown as 15 minutes.
- Given several matching edit/management targets, when the student reviews candidates, then the server presents numbered choices and no target is written before selection and confirmation where required.
- Given exactly one incomplete task and an explicit completion request, when resolved, then only that task completes immediately; ambiguous completion waits for a server-owned selection.
- Given reminder cancellation or item deletion, when proposed, then only explicit confirmation applies it; cancellation retains the reminder item and deletion is transactional.
- Given malformed/incomplete model output or stale changed targets, when action application is attempted, then no domain data changes and the user receives a controlled clarification or retry result.
- Given the representative-device action benchmark, when rerun for Story 6, then the result reports exact task/reminder parsing outcomes and zero unauthorized mutations.

## Implementation Notes

Planning is complete at the ticket contract level. Implementation must extend the read-only Story 5 foundation rather than replacing it.

Implemented Story 6 mutation proposals, exact-preview confirmation, target selection, stale snapshot checks, atomic writes, DST-safe local time parsing, and Story 6 benchmark dispatch. Verification: 34 focused chat tests, 96 organizer tests, Django migration/check, and 6 browser tests pass.

## Plan Change Log

- 2026-12-09: Human explicitly approved proceeding despite the unresolved Story 5 feasibility gate. Existing evidence remains preliminary laptop data (16 GB CPU-only, 40% parsing accuracy, 3.18s median) and must not be presented as representative 4-8 GB validation.
- 2026-12-09: Quick review required direct patches for DST ambiguity, broader mutation routing, invalid reminder edits, concurrent confirmations, no-op edits, and mutation benchmark coverage. KEEP: closed action DTOs, opaque proposals, target snapshots, confirmations, and atomic domain writes.

## Review Triage Log

- quick — 6 findings triaged; 6 patch.
- `organizer/services/chat.py:parse_local_wall_time` — medium — patch — Ambiguous DST wall times were accepted by round-trip normalization. The parser now rejects times with two valid UTC folds and also rejects nonexistent clock-change times.
- `organizer/services/chat.py:process_chat_turn` — medium — patch — Natural-language mutation requests outside the original keyword list could route to read-only inference. Routing now includes task/reminder/create/edit/complete/cancel and common “I need / I have to / remember” language.
- `organizer/views.py:chat_action_confirm` — medium — patch — Invalid or ambiguous reminder appointment values could fall back to the existing appointment. Confirmation now rejects an explicitly supplied invalid appointment and no longer silently preserves the old time.
- `organizer/views.py:chat_action_confirm` — medium — patch — Concurrent confirmations could both pass before a state transition. Confirmation now locks and rechecks the `ChatAction` inside the transaction.
- `organizer/management/commands/benchmark_chat.py` — medium — patch — The command only ran read-only query inference. It now dispatches prompts with `action_kind` through the mutation adapter and validates mutation DTOs.
- `organizer/services/chat.py:validate_mutation_command` — medium — patch — Edit DTOs without a body/date/lead change were accepted as previews. Validation now rejects edit commands with no actual proposed field change.

## Design Notes

Keep the mutation command and apply lifecycle inside `organizer/services/chat.py` and existing organizer domain services. Add one `ChatAction` persistence seam rather than embedding proposal IDs or executable logic in templates or model messages. This matches the architecture's typed DTO, opaque action, snapshot revalidation, and atomic apply lifecycle.

## Verification

**Commands:**
- `python manage.py makemigrations --check --dry-run` -- expected: the Story 6 proposal migration is complete and existing model state is unchanged.
- `python manage.py test organizer.tests.test_chat organizer.tests.test_chat_queries` -- expected: Story 5 retrieval remains green and Story 6 mutation cases pass.
- `python manage.py test organizer` -- expected: the full Django organizer suite remains green.
- `python manage.py check` -- expected: no Django or model configuration errors.
- `node --test organizer/tests/app.test.cjs` -- expected: existing browser behavior remains green; add focused chat proposal coverage if supported.
