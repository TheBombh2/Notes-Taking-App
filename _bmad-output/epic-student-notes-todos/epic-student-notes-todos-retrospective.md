---
epic: epic-student-notes-todos
date: 2026-12-09
verdict: rejected
criteria: declared
headless: false
---

# Retrospective: Student notes and todos (`epic-student-notes-todos`)

## Epic summary

- **Epic:** [Student notes and todos](./epic-student-notes-todos.md) (`epic-student-notes-todos`)
- **Ticket completion:** All 7 tickets are finished by build (`status: built`, `state: review`). **Pending (`pending_tickets`):** none. **Still at `built` (not yet called `done`):** Stories 1–7.
- **User going-in concerns:** None specified.

### Tickets and plan diff ranges

All 7 plan `baseline_revision` SHAs lie strictly on `HEAD` (`9238a38`) in build order 1 → 2 → 3 → 4 → 5 → 6 → 7. Story 7's upper bound (`9238a38`) is inferred to `HEAD` and includes the follow-up Qwen3 routing bugfix (`9238a38`).

| Ref | Title | Status / State | Covers | Risk | Plan Range | Commits (Merges) |
|---|---|---|---|---|---|---|
| 1 | [Capture and receive an appointment reminder](./tickets/story-capture-and-receive-an-appointment-reminder.md) | `built` / `review` | R1, R3 | high | `8cb76f9..320531c` | 2 (0) |
| 2 | [Capture and correct notes and tasks](./tickets/story-capture-and-correct-notes-and-tasks.md) | `built` / `review` | R1, R2 | medium | `320531c..78c97bc` | 3 (1) |
| 3 | [Review and complete actionable items](./tickets/story-review-and-complete-actionable-items.md) | `built` / `review` | R4 | medium | `78c97bc..8db603e` | 9 (1) |
| 4 | [Organize items with tags and lists](./tickets/story-organize-items-with-tags-and-lists.md) | `built` / `review` | R5, R6, R7 | medium | `8db603e..ee61bfc` | 8 (1) |
| 5 | [Ask and retrieve using a local chatbot](./tickets/story-ask-and-retrieve-using-a-local-chatbot.md) | `built` / `review` | R8 | high | `ee61bfc..9e00980` | 2 (0) |
| 6 | [Create and safely manage tasks and reminders](./tickets/story-create-and-safely-manage-tasks-and-reminders.md) | `built` / `review` | R8 | high | `9e00980..5dcde7f` | 2 (0) |
| 7 | [Organize notes, tags, and lists in chat](./tickets/story-organize-notes-tags-and-lists-in-chat.md) | `built` / `review` | R8 | medium | `5dcde7f..9238a38` *(inferred to HEAD)* | 2 (0) |

- **Epic-wide range:** `8cb76f9..9238a38` — 28 commits total, 3 merges (3 measured: `merges_measured == merge_count`), 0 binary revisions.

### Evidence inventory

- **Available and read:**
  - Epic spec: [epic-student-notes-todos.md](./epic-student-notes-todos.md) (declares Requirements R1–R8, Constraints C1–C5, and `Done when` criteria).
  - All 7 story files and 7 story plans under [tickets/](./tickets/).
  - 3 supplementary plans: [plan-vapid-browser-acceptance.md](./plan-vapid-browser-acceptance.md), [plan-study-ledger-direction-across-app.md](./plan-study-ledger-direction-across-app.md), [plan-qwen3-intent-routing-reliability.md](./plan-qwen3-intent-routing-reliability.md).
  - Tracking/benchmark artifacts: [deferred-work.md](./deferred-work.md), [story-5-benchmark-preliminary.json](./tickets/story-5-benchmark-preliminary.json), [story-7-benchmark-results.json](./tickets/story-7-benchmark-results.json).
  - Companion/run docs: [child chatbot PRD](./tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md), [parent architecture](./arch-epic-student-notes-todos/arch-epic-student-notes-todos.md), [child architecture](./tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md).
  - Full git history and code diff (`8cb76f9..9238a38`), plus automated test suites (129 Django tests, 8 Node tests).
- **Missing / narrowed scope:**
  - **Session logs:** Absent from the repository. Process-lesson analysis from raw session transcripts is skipped (narrowed to plan Change Logs, Review Triage Logs, and git commits).
  - **Previous retrospective:** None exists (first epic in repository).
  - **Representative-device (4–8 GB RAM) benchmark logs:** Absent — only 16 GB laptop preliminary runs exist.
  - **Story 6 benchmark results:** No benchmark JSON file exists for Story 6.
  - **Timed student usability study (<= 5s prompt-to-inbox):** No measurement record exists.
  - **Multi-browser Windows 11 push delivery & 99%/60s operating-period log:** Only one Firefox reminder acceptance is recorded; Chrome/Edge, Task Scheduler crash-restart, and 99%/60s measurement are absent.

## Findings

All findings below are verified against primary repository sources (`8cb76f9..9238a38`).

### Aggregate views

#### 1. Architecture delta
- **Clean layering, zero import cycles** (checked via AST import graph across `config/` and `organizer/`): `models` ← `queries`, `services/classification`, `services/reminders`, `services/web_push` ← `services/dispatch`, `services/chat`, `forms` ← `views`.
- **View-layer business logic leakage (Pattern / Layering boundary):** Unlike Stories 1–4 (which route mutations through `EntryEditForm`/`ListNameForm` and `organizer/services/reminders.py`), Story 6–7 placed 135 LOC of multi-model mutation execution (`create_*`, `edit_*`, `apply_predefined_tag`, `create_and_apply_course_tag`, `assign_list`, `remove_list`, `delete_entry`, `cancel_reminder`) directly inside `organizer/views.py:373-507` (`chat_action_confirm`). *Disposition:* **Defer** (extract into a service module before adding further chat actions).

#### 2. God-class / size growth
Ranked from `git_evidence.py` non-merge churn (`8cb76f9..9238a38`; `merges_measured == merge_count == 3`, `binary_revisions == 0`) and verified against current file sizes:
- **`organizer/services/chat.py`** — **1,139 LOC** (net +1,139 across 6 commits in Stories 5–7 and `9238a38`), 27 functions; `process_chat_turn` alone is **283 LOC** (`:857-1139`), `LocalChatAdapter` is **235 LOC** (`:342-576`), `validate_mutation_command` is **110 LOC** (`:157-266`), `format_action_preview` is **107 LOC** (`:691-797`). Grew incrementally across Stories 5, 6, 7, and the Qwen3 bugfix without splitting transport, validation, routing, preview formatting, and execution. *Disposition:* **Defer** (split by responsibility when next modifying chat).
- **`organizer/views.py`** — **592 LOC** (19 functions); `chat_action_confirm` is **135 LOC** (`:373-507`), `chat_action_select` is **68 LOC** (`:302-369`). *Disposition:* **Defer** (co-remediate with service extraction above).
- **`organizer/tests/test_chat.py`** — **1,443 LOC** (69 test methods); legitimately large test module, though splitting by read/mutation/organization would aid maintenance. *Disposition:* **Accept as-is**.

#### 3. Duplication map & pattern divergence
- **Divergent DST & wall-time parsing (`organizer/forms.py:118-168` vs `organizer/services/chat.py:parse_local_wall_time`):** `EntryEditForm.clean` rejects nonexistent spring-forward DST times but silently accepts ambiguous fall-back times as `fold=0` (and compares full-precision timestamps with seconds against minute-granularity `datetime-local`), whereas `chat.py` rejects both nonexistent and ambiguous DST times. *Disposition:* **Fix now** (unify into one shared local-time parser).
- **Repeated `ZoneInfo` fallback logic** across `organizer/forms.py:81-84,114-116,147-149`, `organizer/queries.py:51-54,114-117`, and `organizer/services/chat.py:319-323` — while `organizer/services/chat.py:692` (`format_action_preview`) forgot the guard entirely. *Disposition:* **Fix now** (use shared `resolve_local_timezone`).
- **Duplicated deterministic classifier (`organizer/services/classification.py:6-33` vs `organizer/static/organizer/app.js:27-42`):** Currently in sync, but any future cue/verb update requires editing both files. *Disposition:* **Accept as-is** (note drift risk).
- **Missed-reminder visibility divergence (`organizer/queries.py:46,76,94` vs `organizer/queries.py:166-171`):** Today/Upcoming (`ACTIVE_REMINDER_STATES`) explicitly includes `"missed"` reminders (patched in Story 3 triage, `story-review-and-complete-actionable-items-plan.md:89`), whereas `retrieve_chat_records` for `reminder_state == "scheduled"` filters to `["pending", "sending", "accepted"]` only, hiding missed reminders from general chat queries (observed live in Behavior verification). *Disposition:* **Fix now**.

#### 4. Spec-to-implementation reconciliation
- **Unresolved Story 5 representative-device (4–8 GB RAM) feasibility gate (`epic-student-notes-todos.md:52,87-90`, `prd-epic-local-ai-chatbot.md:40,120-122,132,170`):** All benchmarks ran on a 16 GB MSI laptop (`representative_4_8_gb: false`). Preliminary accuracy is **85.0%** on Story 5 prompts (`tickets/story-5-benchmark-preliminary.json:19`) and **20.0%** on Story 7 prompts (`tickets/story-7-benchmark-results.json:19`), both below the ≥98% provisional aspiration; no Story 6 benchmark exists. Stories 6–7 proceeded via explicit human override (`story-create-and-safely-manage-tasks-and-reminders-plan.md:102`, `story-organize-notes-tags-and-lists-in-chat-plan.md:32`). *Disposition:* **Fix now** (either run representative 4–8 GB gate or formally reconcile/revise the epic `Done when` & PRD targets via `bmad-agent-po`).
- **Unverified Story 1 multi-browser matrix & 99%/60s delivery target (`epic-student-notes-todos.md:54`, `deferred-work.md:4-6`, `plan-vapid-browser-acceptance.md:30-32`):** Only one Firefox background-tab delivery is recorded; Chrome/Edge on Windows 11, Task Scheduler crash-restart, and 99%/60s operating-period evidence are missing. *Disposition:* **Fix now** (complete acceptance evidence or narrow epic `Done when`).
- **Unverified Story 2 <= 5s student capture-time target (`epic-student-notes-todos.md:51`, `story-capture-and-correct-notes-and-tasks.md:46`):** No timed student test measurement is recorded. *Disposition:* **Defer** (or reconcile spec to drop student timing gate for prototype).
- **Deferred Story 5 UX/architecture gaps (`deferred-work.md:7-12`, `story-ask-and-retrieve-using-a-local-chatbot-plan.md:114-115`):** Inference timeout is `90s` (`organizer/services/chat.py:14`) vs architecture's `15s` assumption; synchronous inference prevents the pending message from rendering before completion. *Disposition:* **Defer** (reconcile timeout in architecture doc; track async pending UI).
- **Stale entry in `deferred-work.md:1-3`:** Still lists Story 4 ("Implement Story 4 organization...") even though Story 4 is `built`. *Disposition:* **Fix now** (clean up).

---

### Diff-scope code review (`bmad-review` lenses: `adversarial`, `edge-case-hunter`, `verification-gap`)

*(Verified against primary source files; overlapping findings across lenses are consolidated with all producing lenses noted.)*

1. **Candidate index-shift selects/completes wrong entry** (`edge-case-hunter` — `organizer/models.py:238-246`, `organizer/templates/organizer/chat.html:43-44`, `organizer/views.py:312-317`): `candidate_entries` filters out deleted entries while rendering `forloop.counter`, but `chat_action_select` indexes into the unfiltered `action.candidate_entry_ids`. Deleting an earlier candidate shifts displayed numbers and can complete/modify the wrong entry. *Disposition:* **Fix now**.
2. **Empty `target_keywords` can auto-complete a sole open task without confirmation** (`adversarial` — `organizer/services/chat.py:677-688,1068-1080`): `resolve_action_candidates` does not return `[]` when `keywords` is empty, returning all open tasks; if only one exists, `complete_task` immediately completes it with zero confirmation. *Disposition:* **Fix now**.
3. **Malformed `device_timezone` crashes preview & unhandled exceptions lock out chat for 105s** (`adversarial`, `edge-case-hunter` — `organizer/services/chat.py:691-692,857-1139`): `format_action_preview` calls raw `ZoneInfo(...)` without fallback, and `process_chat_turn` only catches `ChatServiceError`, leaving `ChatTurn` stuck in `PENDING` (blocking all turns via `single_pending_chat_turn` until the 105s stale cutoff). *Disposition:* **Fix now**.
4. **Timezone drift & silent `due_at=None` on `chat_action_confirm`** (`adversarial`, `edge-case-hunter` — `organizer/views.py:385-410`): `chat_action_confirm` re-parses naive local times using the current cookie instead of the previewed timezone, and `create_task` (`:402`) does not raise when `parse_local_wall_time` returns `None`. *Disposition:* **Fix now**.
5. **Cancelled reminder schedule interaction broken in both directions** (`adversarial`, `edge-case-hunter`, `verification-gap` — `organizer/views.py:482-496`, `organizer/views.py:143-150`):
   - Body-only `edit_reminder` in chat unconditionally calls `reconcile_schedule`, silently re-arming a `CANCELLED` reminder; editing `lead_seconds` on an unscheduled quick-capture reminder silently no-ops as `APPLIED`.
   - Conversely, `edit_entry` (`:143-148`) ignores `original_schedule.state == CANCELLED`, preventing a user from re-enabling a chat-cancelled reminder at the same appointment/lead time from the Edit UI.
   *Disposition:* **Fix now**.
6. **Concurrent Confirm/Cancel & Clear-during-inference races** (`adversarial`, `edge-case-hunter` — `organizer/views.py:294-298,302-369,389,511-527`): `chat_action_cancel` and `chat_action_select` mutate `ChatAction` without `transaction.atomic()`/`select_for_update()`, allowing Cancel to overwrite an `APPLIED` status; `clear_chat` can delete an in-flight `PENDING` turn or `ChatAction`. *Disposition:* **Fix now**.
7. **Worker `_deliver` crash on deleted reminder & unguarded retry update** (`adversarial`, `edge-case-hunter` — `organizer/services/dispatch.py:102,152-178`): `.get(pk=schedule_id)` raises unhandled `ReminderSchedule.DoesNotExist` if deleted mid-retry (terminating the worker); `.filter(pk=schedule_id).update(...)` omits `state=SENDING`, risking clobbering a newly rescheduled reminder. *Disposition:* **Fix now**.
8. **Broken `capture` error responses** (`adversarial`, `edge-case-hunter` — `organizer/views.py:95-120`): Invalid/503 `capture` renders `inbox.html` without `tag_form` and evaluates `inbox_entries()` outside the `DatabaseError` handler (turning DB outages into HTTP 500). *Disposition:* **Fix now**.
9. **Cross-kind `has_change` validation & `remove_list` ignoring `list_name`** (`adversarial`, `edge-case-hunter` — `organizer/services/chat.py:254-263,792-796`, `organizer/views.py:462-464`): `edit_task` accepts reminder-only fields (and vice versa) as silent no-ops; `remove_list` removes an entry from whatever list it's in even if the user named a different list. *Disposition:* **Fix now**.
10. **Push subscription endpoint edge cases** (`edge-case-hunter` — `organizer/views.py:545-582`): Non-dict JSON (`[]`/`null`) causes HTTP 500; disabling an existing enabled subscription deletes it but returns `{"enabled": true}` from the stale instance. *Disposition:* **Defer** (low-risk local API, easy fix).
11. **Infinite reload loop on Today (`/`) if cookies are disabled** (`adversarial`, `edge-case-hunter` — `organizer/static/organizer/app.js:9-19`): `DOMContentLoaded` reloads `/` unconditionally when `device_timezone` cookie doesn't match without verifying the cookie write succeeded. *Disposition:* **Defer**.
12. **Benchmark bypasses production intent router** (`verification-gap`, `adversarial` — `organizer/management/commands/benchmark_chat.py:79-97`, `organizer/services/chat.py:862-884`): `benchmark_chat` branches on `item["expected"]` instead of `process_chat_turn`'s regex/keyword router, hiding 22/100 Story 7 and 1/100 Story 5 routing mismatches. *Disposition:* **Fix now**.
13. **Key test coverage gaps** (`verification-gap`):
    - No automated test exercises `Tag.Scope.COURSE` (Story 7) through Inbox tag filtering or Item Edit (Story 4) (`organizer/views.py:71-91,126-184,441-453`).
    - `LocalChatAdapter._post_chat` `URLError`/`TimeoutError` mapping (`organizer/services/chat.py:460-478`) and `send_push` payload/HTTP status mapping (`organizer/services/web_push.py:22-56`) have zero direct unit tests.
    - `chat_action_cancel`, `chat_action_confirm` replay idempotency, `edit_reminder` happy path, `chat_action_select` `complete_task` branch, and successful `delete_entry` have no tests (`organizer/views.py:328-343,465-466,482-496,510-527`).
    - `retrieve_chat_records` untested for `kind="any"`, `overdue`, `this_week`/`next_week`, and `missed`/`cancelled` states (`organizer/queries.py:126-189`).
    *Disposition:* **Fix now** (for boundary/safety tests: router parity, course-tag integration, cancel/confirm idempotency, `edit_reminder`, `complete_task` selection) / **Defer** (remaining unit tests).

## Behavior verification

- **Automated suites (run at `9238a38`):**
  - `uv run python manage.py test`: **129/129 passed** (1.57s), `manage.py check`: 0 issues.
  - `node --test organizer/tests/app.test.cjs organizer/tests/service_worker.test.cjs`: **8/8 passed** (99ms).
- **Live end-to-end runtime check (Django `runserver` on isolated temp SQLite DB + `send_due_reminders --once` + live local Ollama `qwen3:1.7b` at `127.0.0.1:11434`):**
  - **Observed working:** Today (`/`) and Inbox (`/inbox/`) load without login; Quick Capture persists Note, Task, and Reminder into Inbox; List creation (`/lists/`) works; Task Edit saves due date, predefined tag, and list membership; Inbox tag filter (`?tags=admin`) filters accurately; Today surfaces task and `/items/<id>/complete/` removes it; `send_due_reminders --once` exits 0; `/chat/` detects local Ollama `qwen3:1.7b`; live mutation `"Create a note: Check lab safety rules"` proposed a confirmation card in **0.29s** and confirming persisted the note to Inbox; `/chat/clear/` cleared history.
  - **Observed defect:** After `send_due_reminders --once` marked a reminder (appointment `19:00`, 15m lead = `18:45`, checked at `18:51` with no push subscription) as `missed`, asking the live chatbot `"What reminders do I have?"` (0.62s warm / 6.79s cold) returned **"I couldn’t find any saved tasks or reminders matching that."** — directly exposing the `retrieve_chat_records` exclusion of `missed` reminders (`organizer/queries.py:166-171`).
- **Not exercised in this retro:** Live Web Push browser notification display on Windows 11 Chrome/Edge/Firefox, Windows Task Scheduler logon/crash-restart, and 4–8 GB RAM representative-device benchmarking (hardware/OS setup external to this session).

## Previous-retro follow-through

No previous epic retrospective file exists in this repository (`epic-student-notes-todos` is the first epic); there were no prior action items to follow through on.

## Action items

All items below are **proposed** (not auto-applied by this retrospective). Code remediations are for the normal dev loop (`bmad-build` / Amelia); spec reconciliations are for the Product Owner (`bmad-agent-po` / Sofia) after human confirmation.

### Proposed code & test remediations (Fix now)

1. **Fix candidate selection index-shift bug** — *Owner: Dev (`bmad-build`)*
   - Submit `candidate.pk` in [chat.html](../../organizer/templates/organizer/chat.html#L43-L44) and resolve by PK membership in `action.candidate_entry_ids` in [views.py](../../organizer/views.py#L312-L317) (and persist `target_entry`/`target_snapshot` when saving `APPLIED` in `complete_task`).
2. **Block empty `target_keywords` from matching entries / auto-completing tasks** — *Owner: Dev (`bmad-build`)*
   - Return `[]` in `resolve_action_candidates` ([chat.py](../../organizer/services/chat.py#L677-L688)) when `keywords` is empty so `complete_task` ([chat.py](../../organizer/services/chat.py#L1068-L1080)) cannot complete an unrelated sole open task without confirmation.
3. **Include `missed` reminders in general chat queries** — *Owner: Dev (`bmad-build`)*
   - Align `retrieve_chat_records` ([queries.py](../../organizer/queries.py#L166-L171)) with `ACTIVE_REMINDER_STATES` ([queries.py](../../organizer/queries.py#L46)) so missed reminders remain visible to general `"What reminders do I have?"` queries.
4. **Prevent 105-second chat lockouts on malformed timezone or unexpected errors** — *Owner: Dev (`bmad-build`)*
   - Replace raw `ZoneInfo` in `format_action_preview` ([chat.py](../../organizer/services/chat.py#L691-L692)) with `resolve_local_timezone`, and add a fallback `except Exception` in `process_chat_turn` ([chat.py](../../organizer/services/chat.py#L857-L1139)) to transition `ChatTurn` to `FAILED`.
5. **Preserve previewed timezone and validate `due_local` on confirmation** — *Owner: Dev (`bmad-build`)*
   - Persist `timezone_name` in `action.payload` at preview time, parse with it in `chat_action_confirm` ([views.py](../../organizer/views.py#L385-L410)), raise when `create_task` has an unparseable `due_local`, and raise on unhandled `action_kind`.
6. **Fix cancelled-reminder schedule handling in both Chat and Edit UI** — *Owner: Dev (`bmad-build`)*
   - In `chat_action_confirm` ([views.py](../../organizer/views.py#L482-L496)), only call `reconcile_schedule` when `appointment_local` or `lead_seconds` is provided (and reject `lead_seconds` without an appointment); in `edit_entry` ([views.py](../../organizer/views.py#L143-L150)), exclude `original_schedule.state == CANCELLED` from `schedule_unchanged`.
7. **Lock `chat_action_cancel` / `chat_action_select` and guard `clear_chat` during pending turns** — *Owner: Dev (`bmad-build`)*
   - Wrap `chat_action_cancel` ([views.py](../../organizer/views.py#L511-L527)) and `chat_action_select` ([views.py](../../organizer/views.py#L302-L369)) in `transaction.atomic()` + `select_for_update()`, catch `ChatAction.DoesNotExist` / `Entry.DoesNotExist`, and reject `clear_chat` ([views.py](../../organizer/views.py#L294-L298)) while a `PENDING` turn is in flight.
8. **Harden reminder worker `_deliver` against deleted/rescheduled rows** — *Owner: Dev (`bmad-build`)*
   - Use `.filter(pk=schedule_id).first()` at [dispatch.py](../../organizer/services/dispatch.py#L102) and include `state=ReminderSchedule.State.SENDING` on retry/expiry `.update(...)` calls ([dispatch.py](../../organizer/services/dispatch.py#L152-L178)).
9. **Fix `capture` error responses and cross-kind / `remove_list` validation** — *Owner: Dev (`bmad-build`)*
   - Pass `tag_form`, `filters_active`, and `filter_submitted` on 400/503 in `capture` ([views.py](../../organizer/views.py#L95-L120)) and avoid unguarded `inbox_entries()` inside `except DatabaseError`.
   - Split `has_change` per action kind (`edit_task` vs `edit_reminder`) in [chat.py](../../organizer/services/chat.py#L254-L263), validate `payload["list_name"]` on `remove_list` ([chat.py](../../organizer/services/chat.py#L792-L796), [views.py](../../organizer/views.py#L462-L464)), and unify DST/wall-time parsing between [forms.py](../../organizer/forms.py#L118-L168) and [chat.py](../../organizer/services/chat.py).
10. **Route `benchmark_chat` through the production router and close critical boundary test gaps** — *Owner: Dev (`bmad-build`)*
    - Update [benchmark_chat.py](../../organizer/management/commands/benchmark_chat.py#L79-L97) (or add a router-parity test) so benchmarks exercise `process_chat_turn`'s actual routing instead of peeking at `item["expected"]`; add integration tests for `Tag.Scope.COURSE` in Inbox/Edit, `chat_action_cancel`, `chat_action_confirm` idempotency, `edit_reminder` happy path, `chat_action_select` `complete_task`, and `delete_entry`.
11. **Clean up stale `deferred-work.md` entry** — *Owner: Dev / PO*
    - Remove the already-built Story 4 line from [deferred-work.md](./deferred-work.md#L1-L3).

### Proposed spec reconciliations & acceptance evidence

12. **Resolve or formally reconcile the Story 5 4–8 GB RAM feasibility gate** — *Owner: Product Owner (`bmad-agent-po`) & User*
    - Either run the 100-prompt benchmark on an actual 4–8 GB RAM device (including Story 6 and re-running Story 7 after routing fixes) or formally amend [epic-student-notes-todos.md](./epic-student-notes-todos.md#L52) and [prd-epic-local-ai-chatbot.md](./tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md#L40) to record the revised parsing accuracy target and hardware scope.
13. **Resolve or formally narrow Story 1 multi-browser & 99%/60s acceptance and Story 2 ≤ 5s student timing** — *Owner: Product Owner (`bmad-agent-po`) & User*
    - Complete Chrome/Edge Windows 11 push acceptance, Task Scheduler crash-restart, 99%/60s measurement, and ≤ 5s capture timing — or formally narrow those `Done when` criteria in [epic-student-notes-todos.md](./epic-student-notes-todos.md#L51-L54) for the prototype.

### Process lessons (Preventing the next one)

14. **Require cross-story boundary checks and real-router benchmarks** — *Owner: Process / Review checklist*
    - Every epic adding a second surface over existing domain models (e.g., Chatbot over Organizer) must include at least one integration test exercising the new surface's outputs through the original surface's views/forms, and benchmarks must invoke the production router rather than branching on expected labels.
15. **Record executed verification output in every plan and enforce size-split triggers** — *Owner: Process / Dev*
    - Plans for Stories 4, 5, and `plan-study-ledger-direction-across-app.md` listed verification commands without recording pass/fail outputs; require recorded command results before marking `built`, and split service/view modules before they cross ~500 LOC (`chat.py` reached 1,139 LOC across 4 sessions).

## Decision records

Three decisions from the story plans passed the ADR test (hard to reverse, surprising without context, real trade-off, no existing `adr-*.md`). All three were approved by the user and written under `docs/decisions/`:

| Decision | Source Plan & Commit | User Decision | File Written |
|---|---|---|---|
| Treat Web Push provider HTTP acceptance (`accepted_at`) as the measurable delivery event | [Story 1 plan](./tickets/story-capture-and-receive-an-appointment-reminder-plan.md#L102), `c3b5de3` | Approved | [adr-web-push-provider-acceptance-metric.md](../../docs/decisions/adr-web-push-provider-acceptance-metric.md) |
| Enforce closed DTOs and server-owned confirmation lifecycle for local chatbot mutations | [Story 6 plan](./tickets/story-create-and-safely-manage-tasks-and-reminders-plan.md#L32-L45), `5dcde7f` | Approved | [adr-server-owned-chat-mutation-lifecycle.md](../../docs/decisions/adr-server-owned-chat-mutation-lifecycle.md) |
| Enforce single-list membership via nullable FK and separate `Tag.Scope` for chatbot course tags | [Story 4 plan](./tickets/story-organize-items-with-tags-and-lists-plan.md#L97-L99), [Story 7 plan](./tickets/story-organize-notes-tags-and-lists-in-chat-plan.md#L42), `7151103`, `f58ea3c` | Approved | [adr-single-list-fk-and-scoped-tags.md](../../docs/decisions/adr-single-list-fk-and-scoped-tags.md) |

## Acceptance verdict

- **Verdict:** **`rejected`** (machine verdict accepted by user)
- **Criteria basis:** **Declared** — judged against Requirements R1–R8 and `Done when` in [epic-student-notes-todos.md](./epic-student-notes-todos.md#L30-L58).
- **Evidence behind the call:**
  1. **Unmet declared `Done when` gates:** The Story 5 representative 4–8 GB RAM feasibility gate was never run (`representative_4_8_gb: false` on all runs; preliminary 16 GB laptop accuracy is 85.0% on Story 5 and 20.0% on Story 7 vs the ≥98% provisional target; no Story 6 benchmark exists). Story 1's Windows 11 Chrome/Edge matrix, Task Scheduler crash-restart, and 99%/60s measurement remain unverified, and Story 2's ≤ 5s student capture-time test has no measurement record.
  2. **Blocking cross-story safety & runtime defects:** Live verification confirmed that general chatbot queries hide `missed` reminders (`organizer/queries.py:166-171`), and code review confirmed wrong-entry selection on candidate deletion (`organizer/views.py:312-317`, `organizer/models.py:238-246`), unconfirmed auto-completion on empty `target_keywords` (`organizer/services/chat.py:677-688,1068-1080`), 105-second chat lockout on unhandled errors (`organizer/services/chat.py:691-692,857-1139`), cancelled-reminder re-arming/blocking mismatch (`organizer/views.py:143-150,482-496`), worker `_deliver` crash on deleted reminders (`organizer/services/dispatch.py:102`), and `benchmark_chat.py:79-97` bypassing the production router.
  3. **All 7 tickets remain at `status: built` / `state: review`** (no `pending_tickets`), so closure awaits remediation of the fix-now items and resolution or formal reconciliation of the unmet `Done when` criteria through Sofia (`bmad-agent-po`).

## Open questions

1. **4–8 GB RAM hardware availability:** Will a representative 4–8 GB RAM device be used to run the Story 5–7 chatbot feasibility benchmark, or should the epic/PRD formally revise the hardware target and ≥98% parsing aspiration?
2. **Prototype acceptance bar for Story 1 & Story 2:** Should Chrome/Edge push acceptance, the 99%/60s operating-period measurement, and the ≤ 5s student capture-time test be executed before closing this epic, or formally scoped out of this prototype's `Done when` criteria?
3. **Synchronous vs asynchronous chat inference UX:** Should the deferred Story 5 items (90s vs 15s timeout and non-blocking pending message display in [deferred-work.md](./deferred-work.md#L7-L12)) be remediated now or accepted as prototype limitations?
