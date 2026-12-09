# Project Retrospective

*Concise summary distilled from [`_bmad-output/epic-student-notes-todos/epic-student-notes-todos-retrospective.md`](../_bmad-output/epic-student-notes-todos/epic-student-notes-todos-retrospective.md) and the subsequent remediation (`7206e8c`) and closure (`275f3fd`).*

## What Worked

- **Django + SQLite monolith kept velocity high:** One app (`organizer/`) with clean layering (`models` → `queries`/`services` → `forms` → `views`, zero import cycles) let us ship all MVP features plus Web Push reminders and a local AI chatbot.
- **Deterministic quick capture:** Keeping type classification rule-based in Python + JS avoided external API latency and made capture instant and testable.
- **Automated testing & adversarial code review:** Building 141 Django tests and 8 Node tests caught regressions quickly, and the BMAD retrospective review surfaced subtle concurrency, timezone, and chatbot safety bugs before closure (all fixed in commit `7206e8c` with dedicated regression tests in `test_retro_remediations.py`).
- **Server-owned AI safety:** Requiring strict Pydantic DTOs and explicit server-side confirmation (`ChatAction`) prevented the local LLM from ever performing unauthorized writes.
- **Documenting decisions early:** Recording ADRs under `docs/decisions/` kept architecture trade-offs clear across stories.

## What Did Not Work / Challenges

- **Module size growth in chat code:** `organizer/services/chat.py` grew past 1,100 LOC across Stories 5–7 and routing fixes, and `chat_action_confirm` placed mutation logic directly in `organizer/views.py`.
- **Cross-surface drift:** Adding the chatbot over the existing organizer exposed edge cases between surfaces (e.g., `missed` reminders initially hidden from chat queries, cancelled-reminder handling differences between Chat and Edit UI, and DST/timezone parsing divergence — later unified).
- **Optimistic early targets vs. local hardware:** Early PRD targets (≥98% parsing accuracy on 4–8 GB RAM devices, 99%/60s multi-browser push measurement, ≤5s timed usability study) were too heavy for a two-day workshop prototype and had to be formally reconciled to realistic prototype scope.
- **Benchmark blind spot:** The initial `benchmark_chat` command bypassed the production intent router; fixing this revealed real routing gaps that were then patched.
- **Uneven git/branch workflow:** Most commits landed on `main` from a single contributor; splitting stories more evenly across branches/PRs would have made team ownership clearer.

## Content of the Next Version (v2)

1. **Refactor chat internals:** Split `organizer/services/chat.py` into transport, intent routing, validation, preview, and execution modules, and extract `chat_action_confirm` mutations out of `organizer/views.py`.
2. **Non-blocking chat UI:** Move local Ollama inference to an async/AJAX flow so the UI immediately displays a pending indicator and aligns the timeout with the architecture target.
3. **Fix remaining minor edge cases:** Allow re-enabling a chat-cancelled reminder at the same time in `edit_entry`, guard the timezone cookie reload in `app.js` when cookies are disabled, and harden push-subscription JSON error handling.
4. **Full hardware & browser verification:** Run the 4–8 GB RAM local LLM benchmark and complete Chrome/Edge Windows 11 Web Push + 99%/60s delivery measurements.
5. **Expanded productivity features (if multi-device/hosted):** Optional user accounts, recurring tasks/reminders, and search/export of notes.
