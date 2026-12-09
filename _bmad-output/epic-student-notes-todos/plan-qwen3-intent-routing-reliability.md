---
title: "Improve Qwen3 intent parsing and routing"
type: bugfix
ticket: ""
created: "2026-12-09"
status: built
baseline_revision: "f58ea3cca131a95ff1fe8291e918d8a2b5beeedd"
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
context:
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
  - _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/EXPERIENCE.md
---

<frozen-after-approval reason="human-owned intent - do not modify unless human renegotiates">

## Intent

**Problem:** Qwen3 sometimes returns mutation output that fails the closed validator, and its current prompts misroute or misinterpret creation, date-filtered item queries, and unsupported chitchat.

**Approach:** Use Pydantic-generated Ollama schemas, strip reasoning blocks before parsing, provide each inference request with the student's current local date/time, and strengthen routing instructions with examples. Preserve the existing fail-closed validation and confirmation lifecycle. Success means representative creation, date-query, search, and chitchat prompts produce the intended validated behavior, followed by a reported 100-prompt benchmark score.

## Boundaries & Constraints

**Always:** Keep Ollama loopback-only; keep application validation authoritative; resolve dates in the request's device timezone; preserve confirmation and no-write-on-invalid-output guarantees; log the exact raw Ollama response locally only when validation fails, never send it to remote logs; report the 100-prompt benchmark as preliminary laptop evidence, not representative-device validation.

**Never:** Add cloud fallback; weaken closed DTO validation; change task/reminder persistence, selection, confirmation, or write behavior; expand Story 6 or Story 7 capabilities.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Task creation | "I have to go shopping tomorrow at 4 p.m." with a device timezone | Valid `create_task` proposal with the correct local date and 4:00 p.m. due time | Invalid output remains failed; no write |
| Date-filtered query | "What is on my calendar for tomorrow?" | Query for tasks and reminders constrained to the local tomorrow window | Do not turn date words into search keywords |
| Unsupported chat | "How are you today?" | Polite scope refusal: the app manages local notes, tasks, and reminders | Do not search records or create an action |
| Model formatting | Pydantic schema at temperature zero, with and without `think` | Measure whether output is valid JSON and passes the closed validator | Strip `<think>` blocks; invalid content fails closed |

</frozen-after-approval>

## Code Map

- `organizer/services/chat.py` - `INTENT_SCHEMA`, `MUTATION_COMMAND_SCHEMA`, `validate_intent`, `validate_mutation_command`, `LocalChatAdapter.infer*`, and `process_chat_turn` own schema generation, prompt construction, parsing, keyword routing, and unsupported responses. Currently sends dict schemas and `think: false`, parses content directly, and has no current-time context.
- `organizer/views.py` - obtains the `device_timezone` cookie and passes it to `process_chat_turn`; propagate this timezone to inference rather than using the server timezone.
- `organizer/queries.py` - `retrieve_chat_records` and `chat_calendar_bounds` already support device-local tomorrow windows; reuse them without broadening query access.
- `organizer/tests/test_chat.py` and `organizer/tests/test_chat_queries.py` - cover adapter payloads, strict validation, routing, timezone query bounds, proposal safety, and benchmark command behavior.
- `organizer/management/commands/benchmark_chat.py` and `_bmad-output/epic-student-notes-todos/tickets/story-5-benchmark-prompts.json` - run the existing 100-query benchmark; it records exact parsing accuracy, latency, Ollama version, and digest. Its results are preliminary on this 16 GB development laptop.
- `requirements.txt` - Pydantic is not currently declared; add the v2 dependency required for `model_json_schema()`.

## Tasks & Acceptance

**Execution:**
- [x] `requirements.txt`, `organizer/services/chat.py` - add Pydantic schema models and use their JSON schemas for Ollama requests while retaining the existing application validators.
- [x] `organizer/services/chat.py`, `organizer/views.py` - pass request timezone into every inference path, inject the current local weekday/date/time, strip `<think>` blocks, and add explicit examples/routing for task and reminder creation, date-filtered item queries, item search, and unsupported chat.
- [x] `organizer/services/chat.py` - log the exact raw model content locally only on validation failure; return the existing polite refusal intent with the updated supported-scope copy.
- [x] `organizer/tests/test_chat.py`, `organizer/tests/test_chat_queries.py` - add focused regression coverage for schema/think variants, think-block parsing, date-context generation, safe dispatch, tomorrow filters, and unsupported chat.
- [x] Benchmark output - run the existing 100-prompt Story 5 command against Ollama and record exact pass count, accuracy, median latency, digest, and preliminary evidence label.

**Acceptance Criteria:**
- Given a response containing `<think>...</think>` before its JSON, when parsed, then the block is removed and valid closed-schema JSON is accepted.
- Given invalid model output, when application validation fails, then the turn remains failed and no lookup or mutation is performed.
- Given a request timezone and a relative-date prompt, when any Ollama inference path is called, then its system prompt contains the current weekday, local date, time, and timezone-relevant context.
- Given the sample task, tomorrow calendar, item search, or chitchat prompt, when routed, then it produces the matching validated proposal/query/search/unsupported result without a false keyword-search fallback.
- Given the 100-prompt benchmark runs, when completed, then its report contains exact accuracy and latency and is labeled preliminary laptop evidence.

## Implementation Notes

Investigation found no Pydantic dependency or Pydantic model in the current code; the three Ollama request paths use handwritten schemas. A local probe against Ollama 0.40.21 and `qwen3:1.7b` accepted a Pydantic-generated schema at temperature zero in both `think: false` and omitted-`think` modes. The `think: false` output was JSON but semantically wrong; omitted `think` output omitted an optional body and returned an invalid lead. This two-call probe is not a reliability result; use the benchmark and focused tests after strengthening the schema and prompt.

## Plan Change Log

## Review Triage Log

- **medium** -> `patch` (`organizer/services/chat.py:898-912`): Unanchored `read_request` regex matches Story 7 mutation prompts containing `"list"` or read words mid-sentence (e.g., `"Create a list for my biology notes"`), forcing `mutation_request = False` and routing them to read-only `infer()`.
- **medium** -> `patch` (`organizer/services/chat.py:904-912`): Removing `"note "` from `mutation_request` triggers without adding Story 7 note-creation verbs (`save`, `write`, `keep`, `start`, `capture`, `make`, `store`, `record`) regresses Story 7 note-creation prompts (e.g., `"Keep a note..."`, `"Make a note of..."`, `"Save this note..."`) to read-only `infer()`.
- **low** -> `patch` (`organizer/services/chat.py:472-481, 525-530, 595-600`): Malformed outer Ollama JSON, non-dict JSON bodies, or missing/non-string `message.content` raise `INVALID_OUTPUT` without logging the exact raw Ollama response locally.

## Design Notes

Keep the current distinct read-only, note-search, and mutation DTOs and the deterministic database retrieval path. Pydantic schemas constrain generation; existing validators remain the trust boundary. Route question/search forms before broad mutation keywords so a task query cannot become a mutation. Few-shot dates must be derived from the request's current local date rather than hard-coded. The local probe did not show `think: false` disabling JSON formatting, so do not remove it without comparative benchmark evidence.

## Verification

**Commands:**
- `uv run --with-requirements requirements.txt python manage.py test organizer.tests.test_chat organizer.tests.test_chat_queries` - expected: focused parser, routing, timezone, and safety regressions pass.
- `uv run --with-requirements requirements.txt python manage.py benchmark_chat --prompts _bmad-output/epic-student-notes-todos/tickets/story-5-benchmark-prompts.json --device "Current development laptop (16 GB RAM)" --output _bmad-output/epic-student-notes-todos/tickets/story-5-benchmark-preliminary.json` - expected: exact 100-prompt score and median latency reported, labeled preliminary.
