---
title: "Local chatbot architecture for notes and todos"
template: arch-epic
version: 1.1.0
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - ../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
  - ../../story-ask-and-retrieve-using-a-local-chatbot.md
  - ../../story-create-and-safely-manage-tasks-and-reminders.md
  - ../../story-organize-notes-tags-and-lists-in-chat.md
  - ../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
  - ../../../epic-student-notes-todos.md
  - ../../../../../organizer/models.py
  - ../../../../../organizer/forms.py
  - ../../../../../organizer/queries.py
  - ../../../../../organizer/views.py
  - ../../../../../organizer/urls.py
  - ../../../../../organizer/services/classification.py
  - ../../../../../organizer/services/reminders.py
  - ../../../../../organizer/services/dispatch.py
  - ../../../../../organizer/migrations/0002_tag_organizerlist_entry_organizer_list_entry_tags.py
  - ../../../../../organizer/tests/test_organization.py
  - ../../../../../organizer/tests/test_dispatch.py
  - ../../../../../requirements.txt
  - ../../../../../README.md
  - https://ollama.com/library/qwen3:1.7b
  - https://docs.ollama.com/api/chat
  - https://docs.ollama.com/capabilities/structured-outputs
  - https://docs.ollama.com/faq
companions: []
---

# Local chatbot architecture for notes and todos

## Table of Contents

- [Context and inherited spine](#context-and-inherited-spine)
- [Codebase grounding](#codebase-grounding)
- [Story seam contracts](#story-seam-contracts)
- [Data schema and migrations](#data-schema-and-migrations)
- [Component and state flows](#component-and-state-flows)
- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries)
- [Invariants and decisions](#invariants-and-decisions)
- [Stack](#stack)
- [Spine impact and deferred](#spine-impact-and-deferred)
- [Open questions](#open-questions)
- [References](#references)

## Context and inherited spine

This design covers the local-chatbot Stories 5–7 in the [chatbot PRD](../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md): read-only retrieval, safely confirmed task/reminder management, and confirmed note/tag/list writes. [Story 5](../../story-ask-and-retrieve-using-a-local-chatbot.md)'s Ollama runtime, SQLite transcript, and local-only processing decisions remain unchanged. The PRD's 100-prompt, representative 4–8 GB device gate still controls whether Stories 6 and 7 may proceed.

The [parent epic](../../../epic-student-notes-todos.md) and [parent architecture](../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md) establish a single-student Django/SQLite application on one host. The existing deterministic capture classifier remains unchanged: chatbot inference is a separate, explicitly approved local capability, not a replacement for capture classification. This design adds no hosted application service or remote AI provider.

Story 5 must report exact parsing results for 100 varied English prompts and median ordinary prompt-to-answer time on a representative 4–8 GB RAM device. The PRD's ≥98% parsing and under-five-second median remain provisional aspirations, not proven guarantees. Stories 6 and 7 do not proceed until the gate reports results and the user resolves any miss.

## Codebase grounding

The live app is a small Django monolith. [`Entry`](../../../../../organizer/models.py) already stores note/task/reminder bodies, task due time and completion, tags, and one optional list. [`ReminderSchedule`](../../../../../organizer/models.py) stores the one-to-one reminder schedule; [`reconcile_schedule`](../../../../../organizer/services/reminders.py) keeps it consistent. [`EntryEditForm`](../../../../../organizer/forms.py) already validates device-local task/reminder times, lead bounds, tags, and list membership. `OrganizerList` has case-insensitive name uniqueness; `Tag` currently has only a unique slug and name, and its migration seeds the fixed catalog.

Keep the chatbot in `organizer`: Django renders and validates the chat surface, an organizer service calls the local runtime and maps validated intents to ORM reads or typed domain-service calls, and SQLite remains the sole application store. Do not query or mutate ORM state inside the model adapter. The reminder dispatcher can already stop a claimed schedule when it observes a non-sending state, but a push already accepted by the provider cannot be recalled. The current [requirements](../../../../../requirements.txt) do not include an Ollama SDK; use the local HTTP API with Python's standard library rather than adding an SDK solely for transport.

## Story seam contracts

| Surface | Contract |
|---|---|
| Chat page | `GET /chat/` renders the locally stored transcript and runtime state. A missing runtime is visible but does not prevent navigation elsewhere in the app. |
| Submit question | CSRF-protected form `POST /chat/turn/` accepts one non-empty `message`. It creates a local pending turn, performs one bounded local inference request, stores a completed or failed state, then redirects to the chat page. |
| Clear history | CSRF-protected `POST /chat/clear/` deletes all local chat turns and returns to an empty chat page. |
| Inference adapter | Sends the current question and bounded recent successful turns to `http://127.0.0.1:11434/api/chat`; receives a non-streaming structured intent. The endpoint is fixed to loopback, not user-configurable. |
| Query intent | Closed object with all seven keys required: `intent` (`query`, `clarify`, or `unsupported`), `kind` (`task`, `reminder`, or `any`), `date_window` (`today`, `tomorrow`, `this_week`, `next_week`, `overdue`, `upcoming`, or `all`), `task_state` (`open`, `completed`, or `all`, otherwise null), `reminder_state` (`scheduled`, `missed`, `cancelled`, or `all`, otherwise null), `keywords` (up to five strings of at most 80 characters each, empty when none), and `clarifying_question` (string of at most 300 characters or null). For `query`, state fields must match `kind` (task only, reminder only, or both for `any`). `clarify` requires a non-empty question; `unsupported` performs no lookup. Non-query intents require null filters and empty keywords. Unknown keys, invalid enum values, malformed JSON, or invalid field types fail closed. |
| Query results | The organizer service translates only the validated enums and terms into bounded Django ORM filters over tasks and reminders. Task state maps to `Entry.completed_at`; reminder state maps to `ReminderSchedule.state` (`scheduled` means pending/sending/accepted). Task windows use `due_at`; reminder windows use `ReminderSchedule.appointment_at`. Calendar windows are calculated by application code in the device-local timezone; the model cannot supply SQL, ORM field names, object IDs, or arbitrary date expressions. |
| Answer | The server formats the answer from retrieved database fields. It does not ask the model to invent or restate facts. No matches produce an explicit no-match answer; truncated result sets say they are partial. |

The `keywords` and result-count limits are application constants, not model-selected values. **[ASSUMPTION: start with at most five keywords and 20 displayed results; Product/Engineering can revisit them after Story 5 usability evidence.]** A clarification or unsupported intent is a normal assistant turn and never queries or writes saved records.

### Shared mutation lifecycle

The model emits one closed, typed command per user request; it never emits database IDs, SQL, ORM field names, confirmation decisions, or executable tool calls. The application validates the command and resolves targets from the local database. A missing required detail creates a `needs_clarification` draft and no write. A target with zero matches produces a no-match response; multiple matches create a numbered `awaiting_selection` list from server-owned candidate IDs. Selection identifies only one of those stored candidates and is not confirmation for writes other than the explicitly requested task completion.

For every write except a task completion explicitly requested by the student and resolved to one task (directly or by selecting one numbered candidate), the server constructs a deterministic preview from the validated proposal and current records, stores it as `awaiting_confirmation`, and displays explicit **Confirm** and **Cancel** controls bound to that proposal's opaque ID. A confirm POST can apply only that exact stored proposal; typing a general affirmative cannot confirm another or stale proposal. Clear history cancels pending proposals as well as deleting their linked turns.

Before applying a target mutation, reload the target and compare a snapshot of all fields used in the proposal and preview (including reminder schedule state/times and current tags/list). If those fields changed after the preview, do not apply; show the current values and require a new confirmation. Apply the domain write and mark the proposal applied in one SQLite transaction. A retry of an already-applied or cancelled proposal is a no-op with an explicit result. Validation or database failures leave saved app data unchanged and are reported; they never become success-shaped assistant messages.

Expose selection and approval only through CSRF-protected `POST /chat/actions/<uuid>/select/`, `POST /chat/actions/<uuid>/confirm/`, and `POST /chat/actions/<uuid>/cancel/` routes. Selection accepts a candidate option from that action's stored list, not an arbitrary `Entry` ID. Cancel is available for any unresolved draft; confirm is available only for `awaiting_confirmation`. The action UUID and its state bind the final approval to the exact preview.

### Story 6 — Task and reminder mutations

| Command | Resolution and validation | Apply rule |
|---|---|---|
| Create task | Require a non-empty body/title. An omitted date stays `due_at = NULL`; parse any supplied wall time using the device's IANA timezone and reject invalid or ambiguous local times for clarification. | Show body and optional local due time; save an `Entry(kind=TASK)` only after confirmation. |
| Create reminder | Require body and a specific appointment time; ask for the time if absent. Interpret in device-local timezone; default an omitted lead to 900 seconds and enforce the existing 300–2,592,000 second range. | Show body, appointment, timezone, and lead; in one transaction create the reminder `Entry` and reconcile its `ReminderSchedule` after confirmation. |
| Edit task/reminder | Resolve only matching entries of the requested kind. Permit body changes and task due-time or reminder appointment/lead changes; omitted fields remain unchanged. | For ambiguous matches require a selection first; then summarize before/after fields and require confirmation. Reuse existing validation and `reconcile_schedule`. |
| Complete task | Only an explicit completion request may target an incomplete task. Zero matches reports no match; multiple matches require a numbered selection. | Complete a sole match immediately; after the student selects one of several matches, complete that selected task without a second confirmation. Never complete reminders. |
| Cancel reminder | Resolve a reminder and its schedule; multiple matches require selection. Cancellation changes schedule state only and keeps the `Entry`. | Pending/sending schedules get a cancellation preview and require confirmation. If a send is already in flight, it may still reach the provider. An accepted, missed, or already-cancelled schedule has no cancellable future dispatch; report its state without claiming a change. |
| Delete entry | Resolve the requested note/task/reminder; multiple matches require selection. | Require explicit confirmation for every deletion. Delete the `Entry`; its one-to-one reminder schedule is removed by the existing cascade. |

For edits, distinguish an omitted field (leave unchanged) from an explicitly cleared optional task due time. A reminder must always have a specific appointment time; chatbot actions do not convert an item's kind. For a reminder edit/create, a missing appointment time blocks the proposal; a missing lead uses the PRD's 15-minute default and the preview shows it. Ambiguous or nonexistent daylight-saving wall times require clarification rather than choosing a fold or normalizing the time silently. Recheck a completion target inside the apply transaction; it must still be incomplete and uniquely match the request, or be the still-valid selected candidate. A uniquely resolved completion remains the sole write exception to confirmation.

### Story 7 — Notes, tags, and lists

| Command | Resolution and validation | Apply rule |
|---|---|---|
| Create note | Require non-empty note content; store it as `Entry(kind=NOTE, body=...)`. | Show the exact note body and require confirmation before insert. |
| Search notes | Use a separate closed `search_notes` intent with one non-empty phrase (at most 2,000 characters); search only `Entry(kind=NOTE)` by case-insensitive body substring, capped at 20 results. | Read-only; no confirmation or mutation. Empty/incomplete queries clarify; answers contain only matching database records. |
| Apply predefined tag | Resolve the tag by exact normalized slug/name from the seeded catalog, and resolve the target entry by kind and content. | Add the tag without replacing existing tags; show the tag and target and require confirmation. |
| Create/apply course tag | Accept only a tag explicitly identified as course-specific; validate name (≤80 characters) and normalized slug (≤50 characters). Reuse an existing course tag; never overwrite or reclassify a predefined tag on collision. | In one confirmed transaction create the course-scoped tag if absent and add it to the selected entry. |
| Create list | Validate a non-empty name within 100 characters and check the existing case-insensitive uniqueness constraint. | Show the name and require confirmation before insert; a duplicate asks for a different name. |
| Assign/remove list membership | Resolve one item and an existing list (for assignment); show current and proposed membership. | Require confirmation. Assignment replaces the item's existing list; removal sets the nullable FK to null. The existing model enforces at most one list per entry. |

List rename/delete and tag deletion/renaming are not chatbot commands in this release. Existing tags are additive: chatbot tagging does not remove other tags, and tag removal is not a Story 7 command. For a compound request, ask the student to choose one operation; create only one action per initiating turn, then handle any remaining operation in a later turn with its own confirmation.

## Data schema and migrations

Additive `organizer` migrations extend the Story 5 transcript with pending mutation proposals and distinguish course-specific tags from the fixed catalog.

`ChatTurn` stores the conversation:

| Field | Type / behavior |
|---|---|
| `id` | Django primary key |
| `user_text` | Required local prompt text |
| `assistant_text` | Nullable answer; absent for pending and failed turns |
| `status` | `pending`, `complete`, or `failed` |
| `failure_code` | Nullable, non-sensitive code such as `runtime_unavailable`, `timeout`, or `invalid_output` |
| `model_id` | Model identifier used for a completed inference; prompt/answer content is not written to server logs |
| `created_at` | Turn start timestamp |
| `completed_at` | Nullable completion timestamp |

Use database constraints so a pending turn has no answer or failure code, a completed turn has an answer and completion time, and a failed turn has a failure code and completion time. Order turns by `(created_at, id)`. No `user_id` is needed for the single-student, no-login prototype. **[ASSUMPTION: keep one transcript rather than introducing multiple named conversations; retain it until the student clears it, with no automatic expiry. Product/Engineering revisits this only if multi-threading or automatic retention becomes a requirement.]**

Add `ChatAction` only for an untrusted mutation command after it has been schema-validated; read-only queries and note searches use their query services directly:

| Field | Type / behavior |
|---|---|
| `id` | Opaque UUID used by selection, confirmation, and cancellation controls |
| `source_turn` | One-to-one FK to the initiating `ChatTurn`, unique to make replayed submissions idempotent |
| `action_kind` | Closed allowlist: `create_task`, `create_reminder`, `edit_task`, `edit_reminder`, `complete_task`, `cancel_reminder`, `delete_entry`, `create_note`, `apply_predefined_tag`, `create_and_apply_course_tag`, `create_list`, `assign_list`, `remove_list`; never a model-provided method or ORM path |
| `payload` | JSONField containing the validated typed DTO; editable only while clarification is in progress, immutable once previewed |
| `status` | `needs_clarification`, `awaiting_selection`, `awaiting_confirmation`, `applied`, `cancelled`, or `failed` |
| `candidate_entry_ids` | Server-generated list of candidate IDs for ambiguity resolution; never accepted from model output |
| `target_entry` | Nullable FK to `Entry` with `SET_NULL`; set only after validating a stored candidate |
| `target_list` | Nullable FK to `OrganizerList` with `SET_NULL`; set only after resolving a list name in application code |
| `target_snapshot` | Nullable JSONField of relevant current values used to detect changes before confirmation, including target list identity/name and current tag/list membership |
| `created_at`, `updated_at`, `completed_at` | Proposal lifecycle timestamps |

Use choices plus database constraints for valid action states and required state data: pending states have no `completed_at`; applied, cancelled, and failed states do. The proposal is local application state, not executable output. Clearing `ChatTurn` rows cascades to their `ChatAction`; there is no separate cloud or browser store.

Extend `Tag` with a `scope` choice of `predefined` or `course`, defaulting existing rows to `predefined`. Keep the existing unique slug and many-to-many entry relation. No `Course` entity exists or is introduced: the scope records that this user-created label is a chatbot-authorized course-specific tag, not a new tag category.

Migration order: add `Tag.scope` with all current catalog rows classified as predefined; create `ChatAction`; preserve existing `Entry`, `ReminderSchedule`, and tag relations. Use a single `transaction.atomic` apply boundary for the action transition and domain write. A failed operation rolls back both; surface the failure and leave a retryable proposal only when its saved target/payload still validates. Schema rollback must be treated as potentially losing proposal state or course-tag provenance; back up the local database first.

Persist the pending row in a short SQLite transaction before inference; never hold a database transaction while the model runs. On success, update that same row with the answer and completion state. On timeout, missing model, runtime error, or invalid output, mark it failed and retain the user's prompt with a stable failure code. The page renders a controlled explanation rather than a traceback. If clear is submitted while inference is in progress, a late response must not recreate a deleted turn.

If the Django process stops before finalizing a turn, the page marks stale pending turns failed with `inference_interrupted` after the request timeout plus a short grace period. The migration must not alter or rewrite `Entry`, `ReminderSchedule`, or existing app data. Clearing chat deletes only `ChatTurn` rows. Reversing the additive migration drops the transcript table and therefore loses chat history; back up the local database before a rollback if that history matters.

## Component and state flows

```mermaid
sequenceDiagram
    actor Student
    participant Page as Django chat page
    participant DB as Local SQLite
    participant Service as Chat service
    participant Model as Ollama on loopback
    participant Query as Organizer ORM query

    Student->>Page: Submit question
    Page->>DB: Save pending local turn
    Page->>Service: Parse question
    Service->>Model: POST structured-output request
    alt Runtime unavailable, timeout, or invalid response
        Model-->>Service: Error or unusable output
        Service->>DB: Mark turn failed with error code
        Page-->>Student: Explain local failure; no lookup or write
    else Valid query intent
        Model-->>Service: Validated query intent
        Service->>Query: Read matching tasks/reminders
        Query-->>Service: Matching local records
        Service->>DB: Save deterministic, record-grounded answer
        Page-->>Student: Show answer and saved transcript
    else Clarification or unsupported request
        Model-->>Service: Clarify or unsupported intent
        Service->>DB: Save controlled response
        Page-->>Student: Ask clarification or explain scope
    end
```

```mermaid
stateDiagram-v2
    [*] --> Parsed: validated typed command
    Parsed --> NeedsClarification: required field missing
    NeedsClarification --> Parsed: student supplies detail
    Parsed --> AwaitingSelection: several targets
    AwaitingSelection --> AwaitingConfirmation: selected target, write needs approval
    AwaitingSelection --> Applied: selected completion target
    Parsed --> AwaitingConfirmation: one target or create, write needs approval
    Parsed --> Applied: explicit completion, exactly one task
    AwaitingConfirmation --> Applied: confirm exact proposal and snapshot unchanged
    AwaitingConfirmation --> Cancelled: cancel exact proposal
    AwaitingConfirmation --> Failed: stale target or invalidated proposal
    Applied --> [*]
    Cancelled --> [*]
    Failed --> [*]
```

`POST /chat/actions/<uuid>/select/` accepts only an option index in that action's stored candidate list. `POST /chat/actions/<uuid>/confirm/` and `/cancel/` are CSRF-protected and accept only an action in the corresponding pending state. Confirm applies the validated payload, compares its target snapshot, and changes action state plus the domain record in one transaction. Duplicate, stale, or mismatched action IDs do not apply a write. Clarification replies are bound to their specific draft action and never constitute confirmation.

The model call is synchronous and non-streaming for Stories 5–7; a bounded request timeout returns control with an explicit failure. **[ASSUMPTION: Product/Engineering starts with a 15-second request timeout; the median target remains under five seconds, and benchmark evidence may justify changing this ceiling.]** A failed turn is visible in history but is excluded from subsequent model context. Full transcript remains browsable; send only the most recent two completed exchanges as context, set Ollama `num_ctx` to 4096, and bound each sent message to 600 characters. Older turns are not summarized or silently deleted. **[ASSUMPTION: Product/Engineering reviews the two-exchange context and 2,000-character current-message limit against the Story 5 benchmark; these are feasibility settings, not product guarantees.]**

## AI and probabilistic boundaries

### Runtime and candidate model

Use the installed Ollama runtime and its local `/api/chat` endpoint. The first benchmark candidate is `qwen3:1.7b`, requested by the user. The Ollama model page currently identifies its quantization as Q4_K_M and download size as about 1.4 GB; this is model-file size, not a claim about peak RAM. The candidate is not the final release model until it passes the Story 5 benchmark on a representative device.

Use a fixed non-streaming structured-output schema, temperature zero, `num_ctx` 4096, and a bounded output size suitable for the intent object. The runtime adapter uses standard-library HTTP with connect/read timeouts and rejects non-loopback endpoints. Reject current messages over 2,000 characters; cap prior messages sent as context to 600 characters each. Do not auto-download a model during a chat request; if the selected model is absent, show setup guidance and leave manual flows available. Record the Ollama version and exact model digest in benchmark evidence so results can be reproduced.

### Validation and trust boundary

Ollama's structured-output mode constrains response shape but does not establish semantic correctness. Parse the response as JSON and validate it again in application code against the closed intent contract above. Reject extra properties, invalid values, oversized keyword/question fields, invalid date-window enums, empty required fields, and unusable output. No automatic repair retry and no permissive fallback to free-form text.

Stories 6 and 7 use a separate closed command DTO with one `action_kind` per mutation request and action-specific allowlisted fields. It may contain user-supplied body text, a local date/time, a lead duration, and tag/list names; it never contains target primary keys. The application resolves records, assigns candidate IDs, validates field bounds, and converts local wall times to aware instants. Missing/ambiguous values produce clarification. Model output can only create or update a pending `ChatAction`; an allowlisted domain service is the only writer. Read-only note search uses its own closed `search_notes` DTO with one bounded phrase and no target IDs or mutation fields; the application applies it only to note bodies, caps results at 20, and formats the response from saved records. Note bodies are not sent back to the model as inference context.

| Capability / service | Data scope | Side effect | Auth & target gate | Approval / idempotency |
|---|---|---|---|---|
| Query saved items | Tasks and reminders | Read only | Local single-student app; filters and targets resolved by ORM | No confirmation; deterministic answers from matched records |
| Search notes | Note entries | Read only | Local single-student app; query restricted to note kind | No confirmation; answer from database records |
| Create/edit task or reminder | One `Entry` and, for reminders, its one `ReminderSchedule` | Create or update | Local same-origin CSRF; typed DTO and target resolved by server | Confirm exact preview; one transaction and one-use action ID |
| Complete task | One incomplete task | Set `completed_at` | Explicit request; server resolves one target or stored candidate | Immediate for one unique match; selection then immediate for multiple; action ID prevents replay |
| Cancel reminder | One reminder schedule | Change schedule state; keep `Entry` | Local same-origin CSRF; schedule re-fetched at confirmation | Confirm pending/sending schedule; report if dispatch is in flight or already terminal |
| Delete entry | One note/task/reminder | Delete entry and cascading schedule | Local same-origin CSRF; target resolved by server and revalidated | Explicit confirmation; one transaction and one-use action ID |
| Create/search note | Note entries | Create or read | Local single-student app; creation validates body, search restricted to note kind | Create requires exact preview confirmation; search is read-only |
| Apply/create course tag | One entry and existing/new tag | Add M2M relation; optionally create scoped tag | Local same-origin CSRF; tag lookup/slug and target resolved by server | Confirm tag plus target; create-and-apply is one transaction |
| Create/assign/remove list | One list and one entry | Create list or update nullable list FK | Local same-origin CSRF; unique name and target/list resolved by server | Confirm exact change; replacing membership shows old and new list |

No separate per-user or tenant check applies in this single-student, no-login app; the Django same-origin/CSRF boundary and loopback deployment assumption remain in force. The model has no direct tool capability, and malicious instructions embedded in entry/note text cannot alter this allowlist or bypass the approval routes.

### Local-only processing and safe degradation

Chat pages and stored turns remain in the local Django application and SQLite database. The Django adapter may call only loopback Ollama; browser code never calls the model directly. Configure Ollama's `disable_ollama_cloud: true` setting (or `OLLAMA_NO_CLOUD=1`) and restart the runtime. Do not use cloud model identifiers, hosted APIs, cloud fallback, telemetry containing prompt/response content, or remote request logging. Model download/update traffic is installation/maintenance traffic and must never include user chat content. Keep Ollama bound to loopback; do not expose this development app or Ollama API to the network.

When Ollama is stopped, the model is missing, a request times out, or output fails validation, store a failed turn and show a specific local-runtime or invalid-response message. Do not retry through a cloud provider, synthesize a data answer, or run a database write. The chatbot may be unavailable, but quick capture, Inbox, Today/Upcoming, reminders, and organization remain usable without it.

### Verification and feasibility gate

- Unit tests use a fake local-model adapter; no test requires Ollama or sends prompts externally.
- Cover valid structured intents, every invalid/extra-field response, clarify/unsupported intents, empty and non-empty retrieval, local-time date windows, and result truncation.
- Simulate connection refusal, missing model, timeout, malformed JSON, and invalid schema; each must save an explicit failed turn and make no saved-item mutation.
- Verify clear-history removes transcript rows, and a late inference result cannot recreate a cleared turn.
- The 100-prompt Story 5 benchmark reports exact field-level parsing accuracy and median prompt-to-complete-answer latency on a representative 4–8 GB RAM device. An unambiguous prompt passes only when every expected filter is exact; an ambiguous/incomplete prompt passes only when it asks for clarification and performs no lookup or write.
- Stories 6/7 tests cover clarification and zero/one/many target resolution, selection restricted to displayed candidates, exact-preview confirmation, confirmation replay, stale-target changes, and transaction rollback with no partial writes.
- Verify unique task completion is immediate, ambiguous completion requires selection only, every other write requires confirmation, cancellation retains the reminder, deletion removes its schedule, and manual edit flows remain unchanged.
- Verify note creation/search, fixed-tag application, course-tag collision/reuse behavior, list-name uniqueness, confirmed membership replacement/removal, and at-most-one list membership. Assert zero unauthorized mutations for every Story 6/7 path.
- Repeat exact parsing measurements for task/reminder actions before Story 6 and organization actions before Story 7; the Story 5 gate alone does not certify their new command schemas.
- Report model and Ollama versions/digest, device RAM/CPU/GPU, context settings, prompt set, failures, and latency distribution. If either provisional PRD aspiration misses, stop before Stories 6 and 7 and return the trade-off to the user.
- Record only aggregate timing, model identifier, and error code in diagnostics; never log chat text or retrieved record content.

## Invariants and decisions

The parent architecture currently runs through AD-8; these chatbot decisions continue its numbering.

### AD-9 — Ollama local runtime and candidate
- **Binds:** E02-FR-01, E02-FR-08, and Story 5's representative-device gate.
- **Prevents:** Adding a hosted inference dependency or treating a model-file size as proof of device feasibility.
- **Rule:** Use Ollama's loopback HTTP API. Benchmark `qwen3:1.7b` first, but do not designate it the release model unless the Story 5 gate passes; record exact runtime/model versions and digest.
- **Why:** Reuses a local runtime with a small quantized candidate while preserving the PRD's model-selection gate.
- [ADOPTED]

### AD-10 — SQLite transcript and explicit clearing
- **Binds:** E02-FR-01 and Story 5's resume/clear-history requirements.
- **Prevents:** Cloud-synced or ephemeral-only chat history and changes to existing note/task persistence.
- **Rule:** Store ordered chat turns in a new `organizer.ChatTurn` table in the existing SQLite database. Retain the full local transcript until the student clears it; clear only chat turns.
- [ADOPTED]

### AD-11 — Structured, read-only intent
- **Binds:** E02-FR-08 and the no-invented-answer rule.
- **Prevents:** Treating model output as SQL, a Django query, or an executable action.
- **Rule:** Accept only a closed structured intent validated in application code. Story 5 can query saved tasks/reminders only; code applies the validated filters and formats answers from matched records.
- [ADOPTED]

### AD-12 — No-cloud processing
- **Binds:** E02-FR-01 and the child PRD's local-only invariant.
- **Prevents:** Cloud inference, remote fallback, and inadvertent prompt forwarding.
- **Rule:** Restrict the adapter to loopback Ollama, disable Ollama cloud features, keep the runtime bound to loopback, and never send chat content to a remote model or remote logs.
- [ADOPTED]

### AD-13 — Fail closed when inference is unavailable
- **Binds:** E02-FR-01, E02-FR-08, and zero unauthorized mutations.
- **Prevents:** Silent success-shaped answers, guessed facts, or writes after model/runtime failure.
- **Rule:** Persist the user turn locally, record a failed status and safe error code, explain the failure, do no lookup/write from unusable output, and keep the manual app flows available. Never cloud-fallback.
- [ADOPTED]

### AD-14 — Explicit approval and deterministic target selection
- **Binds:** E02-FR-02 through E02-FR-07 and the zero-unauthorized-mutations target.
- **Prevents:** Applying a guessed target, treating target selection as write approval, or allowing a general affirmative to confirm an unrelated proposal.
- **Rule:** Resolve targets only in application code. Zero matches performs no action; multiple matches require a server-generated choice before proceeding. Require a confirmation bound to the exact preview for every write except explicit completion of one uniquely matched task; after selecting among multiple completion matches, no second confirmation is required.
- [ADOPTED]

### AD-15 — One-shot validated mutation transactions
- **Binds:** E02-FR-02 through E02-FR-07 and zero unauthorized mutations.
- **Prevents:** Model output directly changing application data, duplicate confirmations, stale edits, and partial writes across related records.
- **Rule:** Persist one typed `ChatAction` per initiating turn. Revalidate its target snapshot at apply time, then perform the action and mark it applied in the same SQLite transaction. Reuse existing domain services for schedule reconciliation; failed validation or persistence leaves domain data unchanged.
- [ADOPTED]

### AD-16 — Scoped course-specific tags
- **Binds:** E02-FR-06 and the parent tag catalog rules.
- **Prevents:** Arbitrary custom-tag categories or chatbot changes to seeded tags.
- **Rule:** Add `Tag.scope` (`predefined` or `course`) with existing tags defaulting to predefined. Chat may apply a predefined tag or create/apply a course tag only after confirmation; slug collisions never reclassify or overwrite a predefined tag. This child decision requires parent AD-7 alignment before Story 7 implementation.
- [ADOPTED — parent AD-7 aligned]

### AD-17 — Reminder cancellation preserves item and delivery truth
- **Binds:** E02-FR-05 and the parent reminder schedule lifecycle.
- **Prevents:** Deleting a reminder when only its schedule was cancelled or promising withdrawal of an already accepted/in-flight push.
- **Rule:** Confirm and cancel only pending/sending schedules, retaining the `Entry`. An in-flight push may still arrive; accepted, missed, or already-cancelled schedules are reported as terminal without claiming that a future dispatch was stopped.
- [ADOPTED]

The parent and child sources define no formal `OKR-N`/`INV-N` identifiers or Passable/Good bands, so this companion binds decisions to the existing `E02-FR` requirements and the measurable targets actually stated in the PRD: at least 98% parsing accuracy over 100 prompts, median ordinary response below five seconds on a representative 4–8 GB device, and zero unauthorized mutations. The accuracy and latency values remain provisional until measured; repeat parsing checks for each new action schema. No decision relaxes those gates or the local-only invariant. All Story 6/7 writes remain behind validated, target-bound contracts; only explicit completion of one matching task bypasses confirmation.

## Stack

| Component | Choice |
|---|---|
| Application | Existing Django app and `organizer` application |
| Data | Existing SQLite database via Django ORM and additive migrations; `JSONField` for validated action payload/snapshots |
| Model runtime | Ollama local server, loopback only |
| Initial model candidate | `qwen3:1.7b`; Q4_K_M, approximately 1.4 GB download per current Ollama library listing; pending benchmark |
| Runtime transport | Python standard-library HTTP client to Ollama `/api/chat`; no new SDK dependency |
| Output format | Ollama JSON Schema structured output, followed by strict application validation |
| UI | Existing Django templates and CSRF-protected form posts; confirmation/selection bound to proposal IDs |

The Ollama model library and API are rolling references; deployment records the concrete runtime/model digest used for the feasibility result.

## Spine impact and deferred

- No cross-epic or external API contract is introduced; no parent contract index exists.
- Parent AD-4 remains the deterministic quick-capture classifier; this local chatbot is a separate product-approved inference path.
- The [parent architecture's AD-7](../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md) describes fixed tags, while the child PRD permits chatbot-created course-specific tags. Amend AD-7 before implementing Story 7; this companion now defines the additive `Tag.scope` contract without editing the parent architecture.
- Story 5 owns chat retrieval, history, clearing, model availability, and the feasibility benchmark. [Story 6](../../story-create-and-safely-manage-tasks-and-reminders.md) and [Story 7](../../story-organize-notes-tags-and-lists-in-chat.md) own the separate mutation and organization commands defined here.
- The test device and feasibility report remain a human-provided gate. If targets miss, do not advance Stories 6/7 without the product trade-off required by the PRD.

## Open questions

- **Feasibility device and result:** Which representative 4–8 GB RAM device will be used, and does `qwen3:1.7b` meet the provisional accuracy and median-latency aspirations there? Owner: Product/Engineering per the child PRD; resolve in Story 5 before Stories 6 and 7.

## References

- [Local chatbot PRD](../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md)
- [Story 5: Ask and retrieve using a local chatbot](../../story-ask-and-retrieve-using-a-local-chatbot.md)
- [Story 6: Create and safely manage tasks and reminders](../../story-create-and-safely-manage-tasks-and-reminders.md)
- [Story 7: Organize notes, tags, and lists in chat](../../story-organize-notes-tags-and-lists-in-chat.md)
- [Parent Django and SQLite architecture](../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md)
- [Ollama qwen3:1.7b library page](https://ollama.com/library/qwen3:1.7b)
- [Ollama chat API](https://docs.ollama.com/api/chat)
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
- [Ollama local FAQ: cloud controls, context, and loopback binding](https://docs.ollama.com/faq)
