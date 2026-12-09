# AI Reflection

Each team member's reflection on working with BMAD agents and GitHub Copilot during the Notes & Todos project — specifically where AI output was **accepted**, **changed**, or **rejected**.

---

## Belal Salem

*Worked on BMAD setup, Story 1 (Web Push appointment reminders), Story 4 (tags & lists, PR #3), Stories 5–7 (local Ollama AI chatbot), and retrospective remediations.*

- **Accepted:**
  - Accepted BMAD's structured Django + SQLite monolith layout (`config/` + `organizer/` with `models`, `queries`, `forms`, `services`, `views`) and the initial scaffolding for migrations, forms, and automated Django/Node tests.
  - Accepted the BMAD retrospective review findings (`epic-student-notes-todos-retrospective.md`), which surfaced real bugs we hadn't noticed manually — including candidate index-shift selection, empty-keyword auto-completion, `missed` reminders hidden from chat queries, and concurrency races on `ChatAction` — and fixed them with regression tests (`7206e8c`).
- **Changed:**
  - Adjusted the local Ollama (`qwen3:1.7b`) intent routing, prompt handling, and timeout settings after live testing showed routing mismatches and slower cold starts than the initial architecture assumed (`9238a38`).
  - Reconciled overly ambitious AI-drafted PRD gates (4–8 GB RAM hardware benchmark, ≥98% parsing accuracy, Chrome/Edge push matrix, and ≤5s timed usability study) to realistic local prototype scope before closing the epic (`275f3fd`).
- **Rejected:**
  - Rejected cloud LLM APIs and distributed task queues (e.g., Celery/Redis) in favor of a local-only Ollama runtime and a single Django management command (`send_due_reminders`) with a Windows named mutex.
  - Rejected letting the LLM mutate SQLite directly; enforced strict Pydantic DTOs and a server-owned confirmation lifecycle (`ChatAction`) so no unauthorized writes can occur.

---

## Phat Duong

*Worked on Story 2 (capture and deterministic type correction, commit `026abb8`, PR #1).*

- **Accepted:**
  - Accepted Copilot's story plan (`story-capture-and-correct-notes-and-tasks-plan.md`) and generated automated test cases in `organizer/tests/test_classification_capture.py` and `organizer/tests/test_schedules.py` to verify Note, Task, and Reminder capture and type-correction persistence.
  - Accepted the minimal template and view wiring (`entry_list.html`, `views.py`) to display saved item types cleanly in the Inbox.
- **Changed:**
  - Refined the type-correction flow during PR #1 review (`Story-2` → `main`) to ensure deterministic type suggestions matched the server rules and stayed reversible without blocking quick capture.
- **Rejected:**
  - Rejected replacing the deterministic rule-based classifier with an AI/LLM call during quick capture, keeping capture instant, local, and predictable.

---

## Habib Rahat

*Worked on Story 3 (Today/Upcoming views, optional task due dates, and task completion, commit `e990bbb`, PR #2) and README updates (`ebd532f`).*

- **Accepted:**
  - Accepted Copilot's implementation structure for Today/Upcoming grouping in `organizer/queries.py`, optional due date/time validation in `organizer/forms.py`, completion endpoint routing (`urls.py`, `views.py`), and the 144 lines of schedule/view tests in `organizer/tests/test_schedules.py`.
  - Accepted the template updates across `today.html`, `item_edit.html`, and `entry_list.html` plus the browser timezone sync helper in `app.js`.
- **Changed:**
  - Adjusted the Today/Upcoming grouping rules and follow-up review fixes so overdue tasks and missed reminders remain visible in active views while completed tasks leave Today/Upcoming cleanly.
  - Updated `README.md` (`ebd532f`) to keep team member info and setup steps accurate for teammates.
- **Rejected:**
  - Rejected adding login/multi-user filtering or extra due-date complexity (such as recurring tasks) to Today/Upcoming so Story 3 stayed focused on the MVP acceptance criteria.
