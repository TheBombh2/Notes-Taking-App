# Team Decision Log

*One line per key team decision (architecture, scope, estimates, and trade-offs). Detailed Architecture Decision Records are stored in [`docs/decisions/`](./decisions/).*

| Date | Decision | Why | Who |
|---|---|---|---|
| 2026-12-03 | Use **Django + SQLite** as a local single-student monolith with no login | Fastest path to persistent storage, migrations, forms, and tests without external services or auth overhead. | Team (Belal, Habib, Phat) |
| 2026-12-03 | Use **deterministic rule-based classification** (Python + mirrored JS preview) for Note/Task/Reminder suggestions | Instant pre-save suggestion with zero cloud dependencies, zero API cost, and predictable override behavior. | Team (Belal, Habib, Phat) |
| 2026-12-03 | Store timestamps in UTC and calculate appointment/Today/Upcoming boundaries in the **browser's IANA timezone** | Keeps reminders accurate for the student's local clock while avoiding naive datetime bugs. | Team (Belal, Habib, Phat) |
| 2026-12-03 | Dispatch reminders via a **local management command (`send_due_reminders`)** polling every 10s + Web Push (VAPID) | Meets the 60s delivery window on a local Windows 11 host without adding Celery/Redis; named mutex prevents duplicate workers. | Belal Salem / Team |
| 2026-12-03 | Treat **Web Push provider HTTP acceptance (`accepted_at`)** as the measurable delivery event, and mark overdue reminders `missed` instead of sending stale pushes | Local apps cannot guarantee OS display or send while asleep/offline; avoids misleading late alerts. *(See [ADR](./decisions/adr-web-push-provider-acceptance-metric.md))* | Belal Salem / Team |
| 2026-12-03 | Adopt a **risk-first story order** (S1 Reminders → S2 Capture → S3 Today/Upcoming → S4 Tags & Lists) | De-risked Web Push and timezone scheduling first on top of the shared capture/inbox foundation. | Team (Belal, Habib, Phat) |
| 2026-12-04 | Enforce **at most one list per entry** (`Entry.organizer_list` nullable `SET_NULL` FK) and **multi-tag OR filtering** from a predefined tag catalog | Keeps organization simple and prevents deleting a list from deleting student entries. *(See [ADR](./decisions/adr-single-list-fk-and-scoped-tags.md))* | Belal Salem / Team |
| 2026-12-04 | Adopt the **Study Ledger** warm-paper UX direction | Clear, calm visual hierarchy for notes, tasks, and reminders without heavy frontend frameworks. | Team (Belal, Habib, Phat) |
| 2026-12-09 | Build the Bonus AI feature as a **separate local chatbot (`/chat/`) using Ollama (`qwen3:1.7b`)** | Keeps student data private on-device with no cloud API keys; core app stays usable if Ollama is offline. | Belal Salem |
| 2026-12-09 | Enforce **closed Pydantic DTOs and a server-owned confirmation lifecycle (`ChatAction`)** for chatbot mutations | Prevents LLM hallucinations from making unauthorized database writes; ambiguous targets force explicit selection. *(See [ADR](./decisions/adr-server-owned-chat-mutation-lifecycle.md))* | Belal Salem |
| 2026-12-09 | Allow **course-specific tags (`Tag.Scope.COURSE`)** via chatbot while keeping manual UI tags predefined | Gives students flexibility for course codes without cluttering the fixed predefined catalog. *(See [ADR](./decisions/adr-single-list-fk-and-scoped-tags.md))* | Belal Salem |
| 2026-12-09 | Reconcile prototype closure scope: defer 4–8 GB RAM benchmark, Chrome/Edge push matrix, 99%/60s operating log, ≤5s usability study, and `edit_entry` cancelled-reminder edge case | Core MVP + local AI chatbot + 141 Django & 8 Node tests are complete; remaining external/hardware checks belong to v2. | Belal Salem / Team |

## Linked Architecture Decision Records (ADRs)

- [`docs/decisions/adr-web-push-provider-acceptance-metric.md`](./decisions/adr-web-push-provider-acceptance-metric.md)
- [`docs/decisions/adr-server-owned-chat-mutation-lifecycle.md`](./decisions/adr-server-owned-chat-mutation-lifecycle.md)
- [`docs/decisions/adr-single-list-fk-and-scoped-tags.md`](./decisions/adr-single-list-fk-and-scoped-tags.md)
