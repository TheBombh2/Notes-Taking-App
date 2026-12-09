---
title: "Ask and retrieve using a local chatbot"
type: feature
ticket: "5"
created: "2026-12-09"
status: built
baseline_revision: "ee61bfca211d03e6d981abb367403a69be3301b1"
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
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/mockups/chatbot-page.html
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The app lacks a separate local chatbot for grounded retrieval, persistent clearable chat history, explicit local-model failures, and a reproducible feasibility gate for low-end devices.

**Approach:** Add `/chat/` as a Django-rendered, read-only Story 5 surface backed by SQLite transcript storage and a loopback Ollama structured-output adapter. Query only validated task/reminder filters against the existing ORM, and report exact benchmark evidence using the current laptop as preliminary evidence before later stories proceed.

## Boundaries & Constraints

**Always:**
- Keep inference loopback-only at `127.0.0.1:11434`; send no chat content to a cloud provider.
- Preserve existing Today, Inbox, Lists, and notification flows when chat or inference fails.
- Persist one chronological local transcript; exclude failed turns from later model context.
- Validate closed structured output completely before ORM lookup or answer formatting.
- Return answers only from retrieved database fields and an explicit no-match result for zero records.
- Mark stale pending turns, runtime errors, timeouts, and invalid output as explicit failed turns without writes.
- Make clear-history confirmation remove chat turns/proposals only, never saved app records.
- Use device-local timezone windows for task/reminder retrieval.
- Add tests for happy, no-match, unavailable, timeout, invalid-output, clear, restore, and 100-prompt benchmark paths.
- Benchmark on the current development laptop by human instruction and report the result as preliminary, not as the representative 4-8 GB RAM gate.

**Never:**
- Do not implement Story 6 mutations or Story 7 note/tag/list writes; do not expose confirmation or write controls.
- Do not invent matches, normalize or guess missing query fields, or submit arbitrary SQL/ORM paths.
- Do not describe laptop-only benchmark evidence as representative-device validation.
- Do not add a remote SDK/provider or user-configurable inference endpoint.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Ask saved items | Prompt, available Ollama, valid query | Grounded answer plus actual task/reminder source records | No match returns a controlled no-match message |
| Resume | Existing `ChatTurn` rows | Chronological transcript restored | Stale pending rows become `inference_interrupted` |
| Clear | Student confirms | Chat turns and proposals deleted | Saved entries remain; late inference cannot recreate a turn |
| Runtime unavailable | Ollama connection refused or missing | Explicit unavailable-turn failure | No lookup/write; manual app routes remain usable |
| Invalid output | Malformed JSON or closed-schema violation | Explicit unusable-response failure | No lookup/write and prompt remains visible |
| Timeout | Inference exceeds bound | Explicit timeout failure | Pending row finalized once, no duplicate submission |
| Unsuitable request | Unsupported intent | No lookup/write, normal clarification or unsupported result | No success-shaped mutation |
| Feasibility | 100 varied prompts on the current laptop | Exact pass/fail parsing report and median ordinary answer time | Label it preliminary; it is not representative-device validation |

</frozen-after-approval>

## Code Map

- `organizer/models.py` -- add `ChatTurn` transcript persistence and constraints; reuse `Entry` and `ReminderSchedule` read models.
- `organizer/migrations/` -- additive migration for chat transcript and database lifecycle constraints.
- `organizer/views.py` -- add chat, submit, clear, and stale-pending request orchestration; preserve existing error patterns.
- `organizer/urls.py` -- add CSRF-protected `chat`, `turn`, and `clear` routes.
- `organizer/services/chat.py` -- new local Ollama transport, strict structured-output validation, bounded ORM query mapping, and database-answer formatting.
- `organizer/queries.py` -- bounded task/reminder retrieval and device-local date-window helpers; no model-provided SQL.
- `organizer/templates/organizer/base.html` -- add Chat to main navigation.
- `organizer/templates/organizer/chat.html` and `organizer/static/organizer/app.css/app.js` -- transcript, pending, answer, no-match, failure, clear-confirmation, responsive, and accessibility states.
- `organizer/tests/test_chat.py` -- Django route/model/service coverage and benchmark/report command tests.
- `organizer/tests/test_chat_queries.py` or one focused chat test module -- closed schema, retrieval, timezone, no-match, and fail-closed cases.
- `requirements.txt` -- no Ollama SDK is needed; keep standard-library HTTP transport unless implementation evidence requires otherwise.

## Tasks & Acceptance

**Execution:**
- [x] `organizer/models.py`, `organizer/migrations/` -- add transcript state and constraints preserving chat history until explicit clearing.
- [x] `organizer/services/chat.py`, `organizer/queries.py` -- implement loopback inference, strict schema validation, bounded ORM reads, grounded formatting, and representative benchmark report support.
- [x] `organizer/views.py`, `organizer/urls.py` -- add submit/clear/chat routes and explicit pending, failure, no-match, restore, and clear behavior.
- [x] `organizer/templates/organizer/base.html`, `organizer/templates/organizer/chat.html`, `organizer/static/organizer/app.css`, `organizer/static/organizer/app.js` -- build the separate responsive chat surface and inherited Study Ledger states.
- [x] `organizer/tests/test_chat.py`, chat test modules -- cover schema, retrieval, failures, history, clear, and benchmark artifact generation.

**Acceptance Criteria:**
- Given a student opens `/chat/`, when history exists or is empty, then the page restores chronological local turns or shows the empty state.
- Given tasks/reminders are saved and the model returns valid query fields, when the student asks a matchable question, then the answer names only matching database records or explicitly reports no match.
- Given Ollama is unavailable or output is malformed/timed out, when the student submits, then a failed turn remains visible and no read or write beyond lookup is performed.
- Given the student confirms clear history, when cleared, then all chat turns/proposals are removed while saved app items remain and a late response cannot recreate a turn.
- Given the 100-prompt laptop benchmark, when it completes, then the report records exact parsing outcomes and median ordinary prompt-to-answer time and labels the evidence as preliminary.
- Given any chat failure, when the student uses main navigation, then existing quick capture, Inbox, Today/Upcoming, Lists, and notification flows remain usable.

## Implementation Notes

- Implemented the local read-only chat surface, SQLite transcript lifecycle, strict structured-output adapter, bounded ORM retrieval, navigation, responsive UI states, and benchmark command.
- At the original build, Ollama was unavailable, so the live 100-prompt benchmark could not execute then. It was later run as preliminary laptop evidence below; this does not count as representative-device validation.
- Preliminary CPU-only run on the MSI GF65 Thin 10UE (16 GB RAM): `qwen3:1.7b`, Ollama 0.40.21, model digest `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`, `num_gpu: 0`, `think: false`. Exact parsing: 40/100 (40.0%); median ordinary-query latency: 3.183983 seconds across 89 completed query answers. This 16 GB result is not the representative 4–8 GB gate and misses the provisional parsing aspiration; leave the gate open. [Prompt set](./story-5-benchmark-prompts.json) · [Full report](./story-5-benchmark-preliminary.json).

## Plan Change Log

## Review Triage Log

- medium — patch — chat.py: the Ollama response body was read with `body.get()` before confirming it was an object; malformed JSON objects such as `null` could escape `ChatServiceError` handling. The response body now fail-closes before field access.
- medium — patch — benchmark_chat.py: timing covered `adapter.infer()` only; ordinary-query benchmarks now include local retrieval and formatting and only ordinary query prompts contribute duration.
- medium — patch — chat.py: format_grounded_answer used Django’s configured timezone instead of the student’s request timezone. Answer formatting now applies the device timezone.
- false — views.py/chat.py: a late clear updates a deleted row with `update_fields`; Django performs an update with no matching row and does not recreate the turn. The cited database-error claim was not reproduced.
- medium — patch — views.py/models.py: pending-turn check and create were not protected by a database invariant. ChatTurn now has a partial unique constraint and chat_turn catches the integrity result.
- medium — patch — chat.py: runtime_available accepted any successful `/api/tags` response. It now requires the configured `qwen3:1.7b` model name in the returned model list.
- medium — patch — organizer/services/chat.py:63: non-string enum fields could raise TypeError instead of producing an invalid-output failure. Type guards now reject malformed enum values, and the regression test confirms the turn is finalized as failed.
- medium — patch — organizer/management/commands/benchmark_chat.py:87-89: failed inference/retrieval durations polluted the ordinary-answer median. Failed prompts no longer contribute latency samples; a benchmark regression test verifies this.
- medium — defer — organizer/services/chat.py:14: the request timeout remains 90 seconds although the architecture's starting assumption is 15 seconds. This pre-existing runtime behavior was not changed by the benchmark; track timeout reconciliation separately.
- medium — defer — organizer/views.py:264: synchronous inference prevents the pending message from rendering until the request completes. Server-side duplicate prevention is already enforced; the deferred gap is immediate pending feedback, required by the UX contract.

## Design Notes

Keep repeatable behavior in one chat service instead of spreading transport/schema logic across views. Preserve existing entry queries and model constraints; only read those records. Use the architecture's one-pending-turn-at-submit lifecycle and a short `urllib`/standard-library HTTP timeout. If Ollama integration evidence differs from the pinned architecture, update the plan before implementation rather than guessing.

## Verification

**Commands:**
- `python manage.py makemigrations --check --dry-run` -- expected: the chat migration is complete and model state is fully represented.
- `python manage.py test organizer.tests.test_chat organizer.tests.test_chat_queries` -- expected: chat lifecycle, strict parsing, grounded retrieval, failures, timezone windows, and clear behavior pass.
- `python manage.py test organizer` -- expected: the full Django organizer suite remains green.
- `python manage.py check` -- expected: no Django configuration or model errors.
- `node --test organizer/tests/app.test.cjs` -- expected: existing browser behavior remains green; add chat UI coverage if the test harness can render it.
- `python manage.py benchmark_chat --prompts ... --device ...` -- expected: exact 100-prompt parsing outcomes and median ordinary response time on a 4-8 GB target device.

