- source_plan: none
  summary: Implement Story 4 organization with predefined tags, tag filtering, and mixed-type lists.
  evidence: Split from the requested Story 1–3 verification and gap-filling work to keep Story 4 independently reviewable.
- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-capture-and-receive-an-appointment-reminder-plan.md`
  summary: Complete supported-browser and 99% provider-acceptance evidence for Story 1 reminder delivery.
  evidence: The existing acceptance plan records one Firefox provider-accepted reminder but no Chrome/Edge coverage or representative measurement of eligible schedules accepted within 60 seconds.
- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot-plan.md`
  summary: Reconcile the 90-second local inference timeout with the architecture's 15-second starting assumption.
  evidence: The chat adapter allows a 90-second request, while the pinned architecture specifies a 15-second initial timeout; review verified the mismatch, which is independent of the benchmark's CPU-mode change.
- source_plan: `_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot-plan.md`
  summary: Show immediate pending feedback while synchronous chat inference is running.
  evidence: The submit view performs inference before redirecting, so the template's pending state cannot render until completion; the UX contract requires visible pending feedback. Server-side duplicate-turn prevention is already present.
