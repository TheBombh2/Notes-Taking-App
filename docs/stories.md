# User Stories & Task Division

*Summary of the 7 stories in [`_bmad-output/epic-student-notes-todos/tickets/`](../_bmad-output/epic-student-notes-todos/tickets/), verified against Git branch and PR history.*

## MVP & Bonus Stories

| Story | Scope | Owner | Branch / PR | Key Acceptance Criteria | Status |
|---|---|---|---|---|---|
| **S1: Capture and receive an appointment reminder** | MVP | **Belal Salem** | `main` | Capture reminder in quick capture; set device-local appointment & 5m–30d lead; save to SQLite; local worker dispatches Web Push within 60s in supported background-tab setup; overdue/unavailable reminders show `missed` fallback in-app. | Done *(Firefox verified; Chrome/Edge deferred)* |
| **S2: Capture and correct notes and tasks** | MVP | **Phat Duong** *(reviewed by Belal Salem)* | `Story-2` → `main` (**PR #1**, `78c97bc`) | Shared quick capture preselects deterministic type (`Note`, `Task`, `Reminder`) before submission; student can accept or override in the same Add action; saved item appears immediately in Inbox and persists across restarts. | Done |
| **S3: Review and complete actionable items** | MVP | **Habib Rahat** | `story-3` → `main` (**PR #2**, `33a54dd`) | Today/Upcoming (`/`) groups undated incomplete tasks, overdue/today items, and upcoming items in device-local timezone; tasks support optional due date/time; marking a task complete persists and removes it from active views. | Done |
| **S4: Organize items with tags and lists** | MVP+ | **Belal Salem** | `Story-4` → `main` (**PR #3**, `3348d19`) | Apply multiple predefined tags to notes, tasks, and reminders; filter Inbox by one or more tags using OR matching and clear filters; create mixed-type lists (`/lists/`) with at most one list per item. | Done |
| **S5: Ask and retrieve using a local chatbot** | Bonus AI | **Belal Salem** | `main` (`ca9ec0a`, `9e00980`) | Separate `/chat/` page powered by local Ollama (`qwen3:1.7b`); answers questions grounded in saved SQLite records (or reports no match); persists and clears local chat history; core app stays usable when Ollama is offline. | Done *(prototype gate reconciled)* |
| **S6: Create and safely manage tasks and reminders in chat** | Bonus AI | **Belal Salem** | `main` (`5dcde7f`) | Create, edit, complete, cancel, or delete tasks and reminders via natural language; ambiguous targets prompt explicit selection; destructive/write actions require server-side confirmation (`ChatAction`) with zero unauthorized writes. | Done |
| **S7: Organize notes, tags, and lists in chat** | Bonus AI | **Belal Salem** | `main` (`f58ea3c`, `9238a38`) | Create and search notes via chat; apply predefined tags or create/apply course-specific tags (`Tag.Scope.COURSE`); create lists and assign/remove items with confirmation before writes. | Done |

## Workflow & Division of Work

- **Planning & BMAD setup:** Team (Belal Salem, Habib Rahat, Phat Duong) aligned on MVP scope, Django + SQLite architecture, UX ("Study Ledger" warm-paper design), and story slicing.
- **MVP implementation:**
  - **Belal Salem** led BMAD setup, Story 1 (appointment reminders & Web Push), Story 4 (tags & lists, PR #3), Stories 5–7 (local Ollama AI chatbot), and retrospective remediations (`7206e8c`).
  - **Phat Duong** implemented Story 2 (capture & type correction, `026abb8`, PR #1).
  - **Habib Rahat** implemented Story 3 (Today/Upcoming & task completion, `e990bbb`, PR #2) and README updates (`ebd532f`).
- **Documentation & Testing:** Automated Django (`141`) and Node (`8`) tests accompanied every story; retrospective findings were fixed in commit `7206e8c` and formally reconciled in `275f3fd`.
