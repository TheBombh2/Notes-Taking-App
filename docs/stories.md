# User Stories & Task Division

*Summary of the 7 stories in [`_bmad-output/epic-student-notes-todos/tickets/`](../_bmad-output/epic-student-notes-todos/tickets/).*

> **Note for team review:** Please confirm/update the **Owner** column below so it accurately reflects who led each story and PR (team members: **Belal Salem**, **Habib Rahat**, **Phat Duong**).

## MVP & Bonus Stories

| Story | Scope | Owner *(confirm)* | Branch / PR | Key Acceptance Criteria | Status |
|---|---|---|---|---|---|
| **S1: Capture and receive an appointment reminder** | MVP | Belal / Team | `main` | Capture reminder in quick capture; set device-local appointment & 5m–30d lead; save to SQLite; local worker dispatches Web Push within 60s in supported background-tab setup; overdue/unavailable reminders show `missed` fallback in-app. | Done *(Firefox verified; Chrome/Edge deferred)* |
| **S2: Capture and correct notes and tasks** | MVP | Belal / Habib *(branch `Story-2`)* | `Story-2` → `main` | Shared quick capture preselects deterministic type (`Note`, `Task`, `Reminder`) before submission; student can accept or override in the same Add action; saved item appears immediately in Inbox and persists across restarts. | Done |
| **S3: Review and complete actionable items** | MVP | Phat / Team *(branch `story-3`)* | `story-3` → `main` | Today/Upcoming (`/`) groups undated incomplete tasks, overdue/today items, and upcoming items in device-local timezone; tasks support optional due date/time; marking a task complete persists and removes it from active views. | Done |
| **S4: Organize items with tags and lists** | MVP+ | Belal / Team *(branch `Story-4`)* | `Story-4` → `main` | Apply multiple predefined tags to notes, tasks, and reminders; filter Inbox by one or more tags using OR matching and clear filters; create mixed-type lists (`/lists/`) with at most one list per item. | Done |
| **S5: Ask and retrieve using a local chatbot** | Bonus AI | Belal / Team | `main` | Separate `/chat/` page powered by local Ollama (`qwen3:1.7b`); answers questions grounded in saved SQLite records (or reports no match); persists and clears local chat history; core app stays usable when Ollama is offline. | Done *(prototype gate reconciled)* |
| **S6: Create and safely manage tasks and reminders in chat** | Bonus AI | Belal / Team | `main` | Create, edit, complete, cancel, or delete tasks and reminders via natural language; ambiguous targets prompt explicit selection; destructive/write actions require server-side confirmation (`ChatAction`) with zero unauthorized writes. | Done |
| **S7: Organize notes, tags, and lists in chat** | Bonus AI | Belal / Team | `main` | Create and search notes via chat; apply predefined tags or create/apply course-specific tags (`Tag.Scope.COURSE`); create lists and assign/remove items with confirmation before writes. | Done |

## Workflow & Division of Work

- **Planning & BMAD setup:** Team aligned on MVP scope, Django + SQLite architecture, UX ("Study Ledger" warm-paper design), and story slicing.
- **Implementation:** Stories were built sequentially along the shared `organizer` code lane (`S1 → S2 → S3 → S4 → S5 → S6 → S7`), using feature branches (`Story-2`, `story-3`, `Story-4`) and code reviews/retrospective remediations.
- **Documentation & Testing:** Automated Django and Node tests accompanied every story; retrospective findings were fixed in commit `7206e8c` and formally reconciled in `275f3fd`.
