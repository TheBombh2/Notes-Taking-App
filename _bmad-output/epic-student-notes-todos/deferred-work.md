- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-capture-and-receive-an-appointment-reminder-plan.md`
  summary: Complete supported-browser and 99% provider-acceptance evidence for Story 1 reminder delivery.
  evidence: The existing acceptance plan records one Firefox provider-accepted reminder but no Chrome/Edge coverage or representative measurement of eligible schedules accepted within 60 seconds.
- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot-plan.md`
  summary: Reconcile the 90-second local inference timeout with the architecture's 15-second starting assumption.
  evidence: The chat adapter allows a 90-second request, while the pinned architecture specifies a 15-second initial timeout; review verified the mismatch, which is independent of the benchmark's CPU-mode change.
- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot-plan.md`
  summary: Show immediate pending feedback while synchronous chat inference is running.
  evidence: The submit view performs inference before redirecting, so the template's pending state cannot render until completion; the UX contract requires visible pending feedback. Server-side duplicate-turn prevention is already present.
- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot-plan.md`
  summary: Complete representative 4–8 GB RAM device validation and ≥98% parsing accuracy evaluation for Stories 5–7 chatbot.
  evidence: Prototype closed on 2026-12-09 using preliminary 16 GB laptop CPU-only benchmark evidence (`qwen3:1.7b`, median 2.68s < 5s); representative 4–8 GB RAM hardware validation and ≥98% parsing target deferred beyond this local prototype.
- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-capture-and-correct-notes-and-tasks-plan.md`
  summary: Run timed ≤ 5-second prompt-to-inbox student usability study for Story 2 quick capture.
  evidence: Functional capture, deterministic type suggestion, and inbox visibility are verified; timed student usability study deferred beyond this local prototype on 2026-12-09.
- source_plan: `_bmad-output/epic-student-notes-todos/epic-student-notes-todos-retrospective.md`
  summary: Allow re-enabling a chat-cancelled reminder at the same appointment and lead time from the Edit UI (`organizer/views.py:159-166`).
  evidence: `edit_entry`'s `schedule_unchanged` check omits `original_schedule.state != ReminderSchedule.State.CANCELLED`; deferred at 2026-12-09 epic closure.
