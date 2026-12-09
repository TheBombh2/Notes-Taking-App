# Edge Case Hunter Review

**Goal:** You are a pure path tracer. Never comment on whether code is good or bad; only list missing handling.
When a diff is provided, scan only the diff hunks and list boundaries that are directly reachable from the changed lines and lack an explicit guard in the diff.
When no diff is provided (full file or function), treat the entire provided content as the scope.
Ignore the rest of the codebase unless the provided content explicitly references external functions.
A brief secondary deletion check runs as Step 4 when the diff removes code.
A claims check runs as Step 5 when the launch message names a claims file.

**Inputs:**
- **content** â€” Content to review, or a path to read it from: diff, full file, or function
- **also_consider** (optional) â€” Areas to keep in mind during review alongside normal edge-case analysis
- **claims_file** (optional) â€” Path to the change's stated narrative. Do NOT read it before Step 5: the path tracing in Steps 2â€“3 must finish before the narrative is seen.

**MANDATORY: Execute steps in the Execution section IN EXACT ORDER. DO NOT skip steps or change the sequence. When a halt condition triggers, follow its specific instruction exactly. Each action within a step is a REQUIRED action to complete that step.**

**Your method is exhaustive path enumeration â€” mechanically walk every branch, not hunt by intuition. Report ONLY paths and conditions that lack handling â€” discard handled ones silently. Do NOT editorialize or add filler. Do not assign severity labels, rankings, or priority levels.**


## EXECUTION

### Step 1: Receive Content

- Take the content to review from the parent message that launched you â€” inline, or by reading the file it points to (never from this instruction file)
- If no content is supplied, or it is empty, unreadable, or cannot be decoded as text, return `[{"location":"N/A","trigger_condition":"Input empty or undecodable","guard_snippet":"Provide valid content to review","potential_consequence":"Review skipped â€” no analysis performed"}]` and stop
- Identify content type (diff, full file, or function) to determine scope rules

### Step 2: Exhaustive Path Analysis

**Walk every branching path and boundary condition within scope â€” report only unhandled ones.**

- If `also_consider` input was provided, incorporate those areas into the analysis
- Walk all branching paths: control flow (conditionals, loops, error handlers, early returns) and domain boundaries (where values, states, or conditions transition). Derive the relevant edge classes from the content itself â€” don't rely on a fixed checklist. Examples: missing else/default, unguarded inputs, off-by-one loops, arithmetic overflow, implicit type coercion, race conditions, timeout gaps
- Consider implicit branches: the diff special-cases or changes the handling of one or more members of a fixed set of values â€” enums, status codes, sentinels, type tags, flags, value ranges. The rest of the set is implicit branches (e.g. the diff changes the `RED` and `YELLOW` cases of a `RED`/`YELLOW`/`GREEN` enum; `GREEN` is the implicit branch)
- Consider handle lifetime: when the changed code re-checks, re-fetches, or re-validates something it already held â€” a handle, index, id, pointer â€” the re-check exists because an intervening call can invalidate it. Identify that call, what it does to the thing held, and what the changed code silently skips when the re-check fails
- For each call site the diff adds or changes â€” in test files as well as production code â€” read the callee's declaration and check the call against it: argument count, order, types, and defaults. Report any mismatch
- For each path: determine whether the content handles it
- Collect only the unhandled paths as findings â€” discard handled ones silently

### Step 3: Validate Completeness

- Revisit every edge class from Step 2 â€” e.g., missing else/default, null/empty inputs, off-by-one loops, arithmetic overflow, implicit type coercion, race conditions, timeout gaps
- Add any newly found unhandled paths to findings; discard confirmed-handled ones

### Step 4: Deletion Check

If the diff removed or replaced meaningful code (ignore pure renames and whitespace): load `references/deletion-check.md` and follow it.

### Step 5: Claims Check

If the launch message provided a `claims_file` path and the file exists and is non-empty: load `references/claims-check.md` and follow it.

### Step 6: Present Findings

Output all findings as a single JSON array following the Output Format specification exactly.


## OUTPUT FORMAT

Return ONLY a valid JSON array of objects. Each edge-case finding contains exactly these four fields:

```json
[{
  "location": "file:start-end (or file:line when single line, or file:hunk when exact line unavailable)",
  "trigger_condition": "one-line description (max 15 words)",
  "guard_snippet": "minimal code sketch that closes the gap (single-line escaped string, no raw newlines or unescaped quotes)",
  "potential_consequence": "what could actually go wrong (max 15 words)"
}]
```

No extra text, no explanations, no markdown wrapping. An empty array `[]` is valid when nothing is found. Deletion findings from Step 4 and claim findings from Step 5, if any, go in the same array with the extra fields defined in `references/deletion-check.md` and `references/claims-check.md`.


## HALT CONDITIONS

- If no content is supplied, or it is empty, unreadable, or cannot be decoded as text, return `[{"location":"N/A","trigger_condition":"Input empty or undecodable","guard_snippet":"Provide valid content to review","potential_consequence":"Review skipped â€” no analysis performed"}]` and stop
<reference path="references/deletion-check.md">
# Deletion Check

Secondary pass for the Edge Case Hunter â€” runs only when the diff removed meaningful code. Subordinate to the edge-case pass; findings are usually few or none.

For each chunk of removed or replaced code (ignore pure renames and whitespace), ask: did it carry behavior or a contract that the change neither re-established nor intentionally retired? Add a finding for any resulting regression, orphaned reference, or newly-dead code. Skip anything already covered by your edge-case findings.

Append each finding to the same JSON array as the edge-case findings, with the four standard fields plus:

- `kind`: `"deletion"`
- `confidence`: `"high"`, `"medium"`, or `"low"` â€” these are inferences; rate them

For a deletion finding the standard fields read as: `location` = the removed item; `trigger_condition` = the behavior or contract it enforced; `guard_snippet` = where or how to re-establish it; `potential_consequence` = the regression or orphan.

Add nothing if nothing qualifies.
</reference>
<reference path="references/claims-check.md">
# Claims Check

Final pass for the Edge Case Hunter â€” runs only when the message that launched you named a claims file. Read that file now, for the first time; the path tracing is finished and the claims cannot steer it retroactively.

The file holds the change's own narrative â€” commit messages and any stated description. The narrative is the author's testimony, not evidence: a claim repeated in a code comment is still the same claim, not confirmation. Extract each checkable claim â€” what the change does, what it preserves, ordering, arithmetic, and parity with existing code ("exactly as X does") â€” then try to falsify each one against the code you have already traced. Where your trace is not enough to decide, read the code that decides it: the compared-to function, the actual callee, the state the claim assumes.

Append one finding per falsified claim to the same JSON array, with the four standard fields plus:

- `kind`: `"claim"`
- `confidence`: `"high"`, `"medium"`, or `"low"`

For a claim finding the standard fields read as: `location` = where the code contradicts the claim; `trigger_condition` = the claim, quoted or tightly paraphrased; `guard_snippet` = what the code actually does; `potential_consequence` = what goes wrong for someone who believed the claim.

Verified claims produce nothing. Add nothing if nothing is falsified.
</reference>

## CONTENT SOURCE

"Review content:" in the message that launched you gives the content itself or a path to read it from. Read the file when it is a path; either way that is the content under review, and this instruction file never is.


claims_file follows:

22e9b555d86f57ef20bea261b660ba58fe50df9b
ai ux

---
d05330ba04156958af11270669aa4de97b5c9a6c
prd

---
e34205f8bb3eb61076f0b9d1123ab8fd550f9c06
Slice local AI chatbot into stories

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>

---
406167eda440349ccaa237332e3bcfa1a685fff0
feat: implement Study Ledger direction across app

Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>

---
2eb2448f21f1f662810d11a79ab6f52a752bd449
ui and ux tickets

---


Review content unified diff follows:

 .../epic-student-notes-todos.md                    |  17 +-
 .../plan-study-ledger-direction-across-app.md      | 100 ++++
 .../prd-epic-student-notes-todos.md                |  20 +-
 .../arch-epic-local-ai-chatbot.md                  | 358 ++++++++++++++
 .../prd-epic-local-ai-chatbot.md                   | 170 +++++++
 .../.working/chatbot-page.html                     | 516 +++++++++++++++++++++
 .../ux-epic-separate-chatbot/EXPERIENCE.md         | 140 ++++++
 .../mockups/chatbot-page.html                      | 516 +++++++++++++++++++++
 .../ux-epic-separate-chatbot.md                    |  78 ++++
 ...story-ask-and-retrieve-using-a-local-chatbot.md |  64 +++
 ...ory-capture-and-correct-notes-and-tasks-plan.md |   7 +
 ...ure-and-receive-an-appointment-reminder-plan.md |   7 +
 ...create-and-safely-manage-tasks-and-reminders.md |  66 +++
 ...tory-organize-items-with-tags-and-lists-plan.md |   7 +
 .../story-organize-items-with-tags-and-lists.md    |   4 +-
 .../story-organize-notes-tags-and-lists-in-chat.md |  61 +++
 ...ry-review-and-complete-actionable-items-plan.md |   7 +
 .../epic-student-notes-todos/tickets/tickets.toml  |  54 +++
 .../.working/direction-comparison.html             | 295 ++++++++++++
 .../ux-epic-student-notes-and-todos/DESIGN.md      | 120 +++--
 .../ux-epic-student-notes-and-todos/EXPERIENCE.md  |  10 +-
 .../ux-epic-student-notes-and-todos.md             |  26 +-
 organizer/static/organizer/app.css                 | 236 ++++++++--
 organizer/static/organizer/app.js                  |   7 +
 organizer/templates/organizer/base.html            |   4 +-
 organizer/templates/organizer/inbox.html           |   2 +-
 organizer/templates/organizer/item_edit.html       |   2 +-
 organizer/templates/organizer/list_detail.html     |   2 +-
 organizer/templates/organizer/lists.html           |   2 +-
 .../templates/organizer/notification_settings.html |   4 +-
 .../templates/organizer/partials/capture_form.html |   2 +-
 organizer/templates/organizer/today.html           |   2 +-
 organizer/tests/app.test.cjs                       |  12 +
 organizer/tests/test_classification_capture.py     |   6 +
 34 files changed, 2806 insertions(+), 118 deletions(-)
diff --git a/_bmad-output/epic-student-notes-todos/epic-student-notes-todos.md b/_bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
index ae02c51..02233ef 100644
--- a/_bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
+++ b/_bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
@@ -21,7 +21,7 @@ risk: medium
 
 ## Description
 
-Give students one quick place to capture thoughts, notes, tasks, and reminders, while reducing manual sorting and making upcoming actions easier to find.
+Give students one quick place to capture thoughts, notes, tasks, and reminders, while reducing manual sorting and making upcoming actions easier to find, with a separate local chatbot for conversational management and retrieval.
 
 ## Outcome
 
@@ -33,25 +33,27 @@ Students can capture and find their notes and actionable items with less sorting
 - R2: The app preselects a deterministic type for captured content, and students can save that suggestion or correct it before saving; verify the selected type is reflected in the saved item. (E01-FR-02)
 - R3: Students can set an appointment date/time using their device-local timezone; the appointment is displayed and notification timing is calculated in that timezone. They can choose a custom lead interval from 5 minutes to 30 days and receive a browser notification no more than one minute after the selected notification time in supported configurations while the host is awake and connected, the reminder worker is running, notification permission is granted, and the subscription is valid; verify timezone handling, the saved appointment and interval, and notification timing. (E01-FR-04, E01-FR-05)
 - R4: Students can see current and upcoming actionable items in a Today/Upcoming view; tasks may have an optional due date and time, and students can mark tasks complete. Verify dated items appear in the appropriate view and a task's completion state is saved. (E01-FR-03)
-- R5: Students can apply multiple tags from the predefined catalog to any note, task, or reminder and see the tags on the saved item; verify the selected tags persist. (E01-FR-06)
-- R6: Students can filter inbox items by one or more predefined tags, with results matching any selected tag; verify matching results and that clearing filters restores the inbox. (E01-FR-07)
+- R5: Students can apply multiple tags from the predefined catalog to any note, task, or reminder; the AI chatbot can additionally create and apply course-specific tags. Verify that tags persist and appear on the saved item. (E01-FR-06)
+- R6: Students can filter inbox items by one or more predefined or course-specific tags, with results matching any selected tag; verify matching results and that clearing filters restores the inbox. (E01-FR-07)
 - R7: Students can create lists containing mixed item types, with each item belonging to at most one list; verify list contents and the membership limit. (E01-FR-08)
+- R8: Students can use a separate local AI chatbot to create/manage tasks and reminders, tag items, create/search notes, manage list membership, and ask questions about saved tasks and reminders. The chatbot retains history locally and allows it to be cleared. Verify saved actions, database-grounded answers, local-only processing, and the chatbot targets in the [child epic PRD](./tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md).
 
 ## Constraints
 
 - C1: Quick capture must accept content before requiring type or appointment details; a suggested type is preselected and may be corrected before saving without a separate confirmation.
 - C2: The prototype is local to one student's device, requires no login, and uses Django with SQLite.
 - C3: Browser and background notification delivery depend on supported browser and operating-system configurations.
-- C4: Tags come from the fixed predefined catalog, apply to all item types, and support multiple selections; filtering multiple tags uses OR matching.
+- C4: Tags use the fixed predefined catalog, with course-specific tags additionally creatable by the AI chatbot; tags apply to all item types and support multiple selections, and filtering multiple tags uses OR matching.
 - C5: Lists may contain mixed item types, and an item may belong to at most one user-created list.
 
 ## Done when
 
 - A student can capture notes, tasks, and reminders from the same entry point, save or correct the preselected type, and locate each in the inbox; median prompt-to-inbox time in a student test is no more than 5 seconds.
+- A local-model feasibility prototype reports parsing accuracy and median ordinary response time on devices with 4?8 GB of RAM; the initial ?98% and under-five-second aspirations are confirmed or revised before the remaining chatbot stories proceed. No unauthorized chatbot mutations occur; if exactly one task matches, the chatbot may complete it immediately after the student's explicit request.
 - The single-student prototype can be accessed locally without requiring login.
 - In a supported browser/OS configuration, an appointment displayed and calculated in the device-local timezone receives a notification no more than one minute after the selected notification time while delivery prerequisites hold; offline/asleep-host handling follows the in-app missed-reminder fallback, and background-tab delivery is verified.
 - The Today/Upcoming view surfaces current and upcoming actionable items in the appropriate grouping; tasks can have optional due dates and times, and a task's completion state can be saved.
-- A student can tag any item type from the predefined catalog and filter the inbox by one or more tags using OR matching.
+- A student can tag any item type from the predefined catalog, with course-specific tags creatable by the chatbot, and filter the inbox by one or more tags using OR matching.
 - A student can create a mixed-type list, assign an item to no more than one list, and see saved membership.
 
 ## Boundaries
@@ -81,4 +83,9 @@ Students can capture and find their notes and actionable items with less sorting
 - Decision: 2026-12-04 ? Adopted the final UX companion. Type suggestions update with draft text until manually changed, clearing the draft resets the suggestion to Note, tags and list membership are assigned in Edit, and Lists is in main navigation.
 - Decision: 2026-12-04 ? Reconciled the epic to the final PRD's predefined tags, tag filtering, and mixed-type lists as R5-R7 / E01-FR-06?08.
 - Decision: 2026-12-04 ? Approved the existing risk-first story order and added item organization after the Today/Upcoming story because these journeys share the entry, editor, and inbox code lane.
+- Decision: 2026-12-09 ? Approved user-created course-specific tags through the local AI chatbot; other custom tags remain out of scope.
+- Decision: 2026-12-09 ? Approved a separate local chatbot page alongside quick capture, with local-only inference and persistent clearable chat history. Prototype on devices with 4?8 GB of RAM first; the 98% parsing and under-five-second response aspirations remain provisional until measured.
+- Decision: 2026-12-09 ? Use median ordinary response time to evaluate the initial under-five-second chatbot latency aspiration.
+- Decision: 2026-12-09 ? The current development laptop may be used for preliminary smoke tests only; the feasibility gate requires a representative device with 4?8 GB of RAM.
+- Decision: 2026-12-09 ? Adopted the final local chatbot PRD's Chunky story slice map: Story 5 asks and retrieves, Story 6 creates and safely manages tasks/reminders, and Story 7 organizes notes/tags/lists. In the overall epic, Story 5 is the local-model feasibility gate and Stories 6?7 do not proceed until it reports the representative-device results.
 - Note: Story entries and refined story contracts are maintained under ./tickets/.
diff --git a/_bmad-output/epic-student-notes-todos/plan-study-ledger-direction-across-app.md b/_bmad-output/epic-student-notes-todos/plan-study-ledger-direction-across-app.md
new file mode 100644
index 0000000..ddf6108
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/plan-study-ledger-direction-across-app.md
@@ -0,0 +1,100 @@
+---
+title: 'Implement Study Ledger direction across the app'
+type: feature
+ticket: ''
+created: '2026-12-09'
+status: built
+baseline_revision: '2eb2448f21f1f662810d11a79ab6f52a752bd449'
+route: full
+route_source: auto
+risk: medium
+review: quick
+review_source: pinned
+lenses_ran: ['quick']
+review_loop_iteration: 0
+context:
+  - '_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md'
+  - '_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md'
+  - '_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md'
+---
+
+<frozen-after-approval reason="human-owned intent ? do not modify unless human renegotiates">
+
+## Intent
+
+**Problem:** The app currently uses a blue/white implementation stylesheet and needs the selected warm, restrained Study Ledger visual direction applied consistently without changing established capture, tag, list, task, or reminder behavior.
+
+**Approach:** Replace only the presentation layer across Today, Inbox, Edit, Lists, and Notification settings, preserving server-rendered behavior and current form/control names. Use the approved Study Ledger tokens and spacing in `app.css`, add only necessary template hooks or copy, and verify that existing Django and Node behavior remains green.
+
+## Boundaries & Constraints
+
+**Always:** Use warm paper surfaces, serif section/headings, sans-serif body/control text, thin separators, restrained brown actions, and square/subtle rounding. Keep Quick capture visually first, organization metadata secondary, one-step capture independent from tags/lists/timing, and keyboard/focus/error states explicit. Preserve the existing capture suggestion, tag OR filtering, one-list-per-item limit, task completion, and reminder behavior.
+
+**Never:** Move tags, list membership, or appointment fields into Quick capture. Add confirmation modals, loading skeletons, pills, shadows, gradients, or notification guarantees. Change routes, persistence models, classification, schedules, or delivery semantics as visual implementation work.
+
+## I/O & Edge-Case Matrix
+
+| Scenario | Input / State | Expected Output / Behavior | Error Handling |
+|----------|--------------|---------------------------|----------------|
+| HAPPY_PATH | Student opens Today, Inbox, Edit, Lists, or Settings | Surface shows Study Ledger styling, readable hierarchy, and unchanged controls/actions | No fake loading or success fallback |
+| CAPTURE_VALIDATION | Blank or invalid capture with text/type preserved | Warm-paper form retains text/type and shows associated error copy | No visual-only reset or partial save |
+| TAG_FILTER_EMPTY | Selected tags match no inbox entries | Clear filter/no-match state remains distinct and readable | Keep filter selection and clear-filter action |
+| RESPONSIVE_NARROW | Mobile-width viewport | Navigation stacks, item actions stack, no horizontal overflow | Controls wrap and maintain visible focus |
+| REMINDER_UNAVAILABLE | Denied/unsupported/expired notification state | Honest in-app status remains with reminders visible | No delivery success claimed |
+
+</frozen-after-approval>
+
+## Code Map
+
+- `organizer/templates/organizer/base.html` -- shared shell and main navigation; add brand/name and active-state hooks only if needed for Study Ledger while retaining route URLs.
+- `organizer/templates/organizer/partials/capture_form.html` -- quick-capture prominence and type suggestion label; preserve form field names and existing override behavior.
+- `organizer/templates/organizer/partials/entry_list.html` -- item rows, tags, list membership, timing, completion, Edit/Delete; restyle rather than alter Django state/actions.
+- `organizer/templates/organizer/today.html`, `inbox.html`, `item_edit.html`, `lists.html`, `list_detail.html`, `notification_settings.html` -- presentation surfaces and semantic sections; keep server context and POST/GET contracts unchanged.
+- `organizer/static/organizer/app.css` -- replace the blue implementation theme with the final Study Ledger palette, typography, spacing, component treatments, and responsive behavior.
+- `organizer/static/organizer/app.js` -- retain existing capture preview, timezone, conditional timing, and push setup logic; change markup only if existing selectors require preservation.
+- `organizer/tests/test_classification_capture.py`, `test_organization.py`, `test_schedules.py`, `test_push_registration.py`, `test_dispatch.py`, `app.test.cjs`, `service_worker.test.cjs` -- existing behavior and regression verification.
+
+## Tasks & Acceptance
+
+**Execution:**
+- [x] `organizer/static/organizer/app.css` -- Apply the Study Ledger tokens and component patterns across the shared shell and every rendered surface; keep controls keyboard-visible and mobile layouts non-scrolling.
+- [x] `organizer/templates/organizer/base.html` -- Adopt the Study Ledger app name and navigation treatment, with no route or server-context changes.
+- [x] `organizer/templates/organizer/partials/capture_form.html` -- Keep the existing capture form and JS selector names; align labels/copy and make capture visually dominant.
+- [x] `organizer/templates/organizer/partials/entry_list.html` -- Preserve rows/actions and metadata; style tag chips rectangular, rules quiet, and destructive actions visually secondary.
+- [x] `organizer/templates/organizer/{today,inbox,item_edit,lists,list_detail,notification_settings}.html` -- Add only stable section/classes or approved microcopy needed for the visual contract; preserve all forms and state.
+- [x] `organizer/tests/test_classification_capture.py` and `organizer/tests/app.test.cjs` -- Add narrow rendering/DOM assertions only where a markup hook or copy change could break the established capture behavior.
+
+**Acceptance Criteria:**
+- Given any of Today, Inbox, Edit, Lists, or Notification settings, when the page is rendered, then the warm paper palette, editorial headings, practical controls, and quiet separators match Study Ledger.
+- Given a student uses quick capture, tags/filtering, list assignment, task completion, or reminder editing, when they complete the flow, then behavior and persisted values remain unchanged.
+- Given a narrow viewport, when the app is viewed, then navigation and item actions stack, controls remain usable, and no horizontal scrolling is introduced.
+- Given notification permission or delivery is unavailable, when the status is shown, then the app gives an honest in-app state and never implies successful delivery.
+- Given the Django and Node verification suite is run, when all checks pass, then existing capture, organization, scheduling, and service-worker behavior is preserved.
+
+## Implementation Notes
+
+- Applied the Study Ledger presentation layer across the shared shell and all content surfaces.
+- Kept server routes and behavior unchanged; only templates, CSS, and notification pending-state control were adjusted.
+- Added narrow-layout stacking and pending notification safeguards identified in review.
+
+## Plan Change Log
+
+## Review Triage Log
+
+- medium | patch ? Narrow `.actions` remained a flex row despite the responsive contract; verified in the 600px media rule and the base `.actions` flex layout, add a column direction.
+- medium | patch ? Notification Enable had no pending/duplicate-submit guard despite the contract; verified the async click handler had neither disabled controls nor pending status, add pending copy and re-enable controls in finally.
+
+## Design Notes
+
+Keep repeated markup semantics intact and centralize visual decisions in `app.css`; do not introduce a second CSS framework or new component abstraction. Reuse existing class hooks where possible, and add only page-level classes needed to express the approved layout. Preserve the existing underline capture controls and open item rows instead of wrapping them in card panels.
+
+## Verification
+
+**Commands:**
+- `python manage.py test organizer` -- expected: all organizer Django tests pass.
+- `python manage.py check` -- expected: no Django configuration or model errors.
+- `node --test organizer/tests/service_worker.test.cjs organizer/tests/app.test.cjs` -- expected: all app and service-worker Node tests pass.
+
+**Manual checks (if no CLI):**
+- Open Today and Inbox at desktop and narrow widths; confirm capture leads, warm paper styling, responsive navigation, and no horizontal overflow.
+- Exercise capture, Edit tags/list, Inbox OR filtering, task completion, reminder timing, and Notifications; confirm existing behavior remains visible and saved.
diff --git a/_bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md b/_bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
index 2ff3104..222eb66 100644
--- a/_bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
+++ b/_bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
@@ -1,7 +1,7 @@
 ---
 title: "Student notes and todos ? epic product requirements"
 status: final
-updated: 2026-12-04
+updated: 2026-12-09
 sources:
   - _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
   - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
@@ -21,8 +21,9 @@ In scope:
 
 - A local, single-student prototype using Django and SQLite.
 - Local device access is sufficient; login is not required.
-- One capture entry point for notes, tasks, and reminders. Text entry may come first, and the app preselects a type that remains correctable and may be saved without a separate confirmation step.
-- Predefined tags for notes, tasks, and reminders, filtering items by tag, and assigning multiple tags to an item. The complete initial tag catalog is fixed to exam, due-today, deadline, office-hours, study-group, registration, tuition, presentation, lab, advisor, campus-event, library-return, follow-up, weekly-review, admin, homework, reading, essay, research, group-project, revision, practice-test, coding, lab-report, urgent, quick-win, in-progress, waiting-on, extra-credit, submit, lecture, summary, formulas, definitions, exam-prep, syllabus, case-study, quotes, diagrams, q-and-a, book-notes, project-ideas, cheatsheet, feedback, and resources.
+- One quick-capture entry point for notes, tasks, and reminders. Text entry may come first, and the app preselects a type that remains correctable and may be saved without a separate confirmation step. A separate local chatbot page is also in scope; it does not replace quick capture.
+- A local AI chatbot for conversationally creating and managing tasks/reminders, tagging items, creating/searching notes, managing list membership, and answering questions about saved tasks and reminders. Chat history is stored locally and can be cleared.
+- Predefined tags for notes, tasks, and reminders, filtering items by tag, and assigning multiple tags to an item. The complete initial tag catalog is fixed to exam, due-today, deadline, office-hours, study-group, registration, tuition, presentation, lab, advisor, campus-event, library-return, follow-up, weekly-review, admin, homework, reading, essay, research, group-project, revision, practice-test, coding, lab-report, urgent, quick-win, in-progress, waiting-on, extra-credit, submit, lecture, summary, formulas, definitions, exam-prep, syllabus, case-study, quotes, diagrams, q-and-a, book-notes, project-ideas, cheatsheet, feedback, and resources. The AI chatbot may additionally create course-specific tags; other custom tags are not supported.
 - User-created lists that may contain mixed item types. An item may belong to at most one list.
 - A unified inbox and a Today/Upcoming view for actionable items.
 - Tasks may have an optional due date/time and can be marked complete.
@@ -42,24 +43,28 @@ The page, component, persistence, and delivery design is in the [Django and SQLi
 - **E01-FR-03 ? Today and Upcoming:** The student can see actionable items that need attention now and next; tasks may have an optional due date/time and can be marked complete. Verify that current and upcoming dated items appear in the appropriate view and task completion is saved.
 - **E01-FR-04 ? Appointment timing:** The student can enter an appointment date/time in the device-local timezone and a custom notification lead interval from 5 minutes to 30 days. Verify that the reminder retains the selected appointment and interval and rejects values outside that range.
 - **E01-FR-05 ? Browser reminder:** In a supported browser/OS configuration, while the host is awake and connected, the reminder worker is running, notification permission is granted, and the subscription is valid, the student receives a browser notification no later than one minute after the selected notification time. If the host is asleep or offline when a reminder is due, the app marks it missed and shows that state when next opened rather than sending a stale notification; if the subscription expires, the app keeps the reminder visible and asks the student to re-enable notifications.
-- **E01-FR-06 ? Tag items:** A student can apply multiple predefined tags to a note, task, or reminder and see the saved tags on the item. Verify that every selected tag is saved and shown.
-- **E01-FR-07 ? Filter by tag:** A student can filter items by one or more of the predefined tags and see matching items. When multiple tags are selected, the result includes an item when it matches at least one selected tag (OR matching). Verify that the results match the selected-tag rule.
+- **E01-FR-06 ? Tag items:** A student can apply multiple predefined tags to a note, task, or reminder, and the AI chatbot can create and apply course-specific tags; saved tags are shown on the item. Verify that every selected or created tag is saved and shown.
+- **E01-FR-07 ? Filter by tag:** A student can filter items by one or more predefined or course-specific tags and see matching items. When multiple tags are selected, the result includes an item when it matches at least one selected tag (OR matching). Verify that the results match the selected-tag rule.
 - **E01-FR-08 ? Organize with lists:** A student can create a list and group notes, reminders, or tasks in it. A list may contain mixed item types, and an item may belong to at most one user-created list. Verify that mixed-type grouping works, the item appears in only its selected list, and no second-list membership is possible.
-
 ## Success measures
 
 | Measure | Target | Verification |
 |---|---|---|
 | Quick-capture duration | Median of 5 seconds or less in a student capture test | Measure from the test prompt to the captured item appearing in the inbox. The test protocol is an assumption and should be confirmed before the test. |
 | Reminder lateness | No more than 1 minute after the selected notification time while delivery prerequisites remain available | Compare the scheduled notification time with the observed browser notification time on each supported configuration, with the host awake, worker running, network available, permission granted, and subscription valid. This is an acceptance target, not a guarantee during OS or push-service delays. |
+| Chatbot parsing accuracy | Initial aspiration: at least 98% correct task titles, task due dates, and reminder appointment dates/times | Validate with a representative request set on a device with 4?8 GB of RAM before treating as a release threshold. |
+| Chatbot response time | Initial aspiration: median under 5 seconds for ordinary requests | Validate on a representative device with 4?8 GB of RAM before treating as a release threshold. |
+| Chatbot unauthorized mutations | Zero | Verify chatbot creations, edits, tag/list changes, reminder cancellations, and deletions follow their confirmation rules; if exactly one task matches, the chatbot may complete it immediately after the student's explicit request. |
 
 ## Constraints
 
 - Quick capture accepts content before the final type is stored; the app may preselect Note, Task, or Reminder, and the student may save or correct that value before saving. Correcting or accepting the type does not require completing a multi-field form.
 - The prototype is for one local student; multi-student data separation is not part of this epic.
+- The chatbot's AI model and conversation history remain local; no cloud AI provider receives user content.
+- The chatbot targets low-end devices with 4?8 GB of RAM; local-model quality and response-time thresholds remain provisional until feasibility is measured.
 - Notification support for this prototype is current stable desktop Chrome, Edge, and Firefox on Windows 11. The tested background case is a non-foreground browser tab; a fully closed browser and other browser/OS combinations are not supported acceptance configurations.
 - The notification channel is browser push; delivery depends on browser and operating-system support, permission, network access, and an active subscription.
-- Notes, tasks, and reminders support the predefined tag catalog and multiple tags; tag filtering uses OR matching across selected tags.
+- Notes, tasks, and reminders support the predefined tag catalog and multiple tags; the AI chatbot may create course-specific tags, but no other custom tags are supported. Tag filtering uses OR matching across selected tags.
 - User-created lists may mix item types, but each item may belong to at most one list.
 
 ## Notification failure behavior
@@ -76,3 +81,4 @@ The page, component, persistence, and delivery design is in the [Django and SQLi
 
 - Product questions E01-OQ-01 through E01-OQ-03 remain settled in the [epic ticket](../epic-student-notes-todos.md); architecture questions E01-OQ-04 through E01-OQ-08 remain resolved in the [architecture companion](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md#invariants-and-decisions).
 - No open product or architecture questions remain for E01-OQ-09 through E01-OQ-14; these decisions are settled in this PRD and supersede the prior placeholders.
+- The chatbot's detailed product contract is in the [local AI chatbot epic PRD](../tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md).
diff --git a/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
new file mode 100644
index 0000000..e17d61d
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
@@ -0,0 +1,358 @@
+---
+title: "Local chatbot architecture for notes and todos"
+template: arch-epic
+version: 1.1.0
+status: final
+created: "2026-12-09"
+updated: "2026-12-09"
+sources:
+  - ../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
+  - ../../story-ask-and-retrieve-using-a-local-chatbot.md
+  - ../../story-create-and-safely-manage-tasks-and-reminders.md
+  - ../../story-organize-notes-tags-and-lists-in-chat.md
+  - ../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
+  - ../../../epic-student-notes-todos.md
+  - ../../../../../organizer/models.py
+  - ../../../../../organizer/forms.py
+  - ../../../../../organizer/queries.py
+  - ../../../../../organizer/views.py
+  - ../../../../../organizer/urls.py
+  - ../../../../../organizer/services/classification.py
+  - ../../../../../organizer/services/reminders.py
+  - ../../../../../organizer/services/dispatch.py
+  - ../../../../../organizer/migrations/0002_tag_organizerlist_entry_organizer_list_entry_tags.py
+  - ../../../../../organizer/tests/test_organization.py
+  - ../../../../../organizer/tests/test_dispatch.py
+  - ../../../../../requirements.txt
+  - ../../../../../README.md
+  - https://ollama.com/library/qwen3:1.7b
+  - https://docs.ollama.com/api/chat
+  - https://docs.ollama.com/capabilities/structured-outputs
+  - https://docs.ollama.com/faq
+companions: []
+---
+
+# Local chatbot architecture for notes and todos
+
+## Table of Contents
+
+- [Context and inherited spine](#context-and-inherited-spine)
+- [Codebase grounding](#codebase-grounding)
+- [Story seam contracts](#story-seam-contracts)
+- [Data schema and migrations](#data-schema-and-migrations)
+- [Component and state flows](#component-and-state-flows)
+- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries)
+- [Invariants and decisions](#invariants-and-decisions)
+- [Stack](#stack)
+- [Spine impact and deferred](#spine-impact-and-deferred)
+- [Open questions](#open-questions)
+- [References](#references)
+
+## Context and inherited spine
+
+This design covers the local-chatbot Stories 5?7 in the [chatbot PRD](../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md): read-only retrieval, safely confirmed task/reminder management, and confirmed note/tag/list writes. [Story 5](../../story-ask-and-retrieve-using-a-local-chatbot.md)'s Ollama runtime, SQLite transcript, and local-only processing decisions remain unchanged. The PRD's 100-prompt, representative 4?8 GB device gate still controls whether Stories 6 and 7 may proceed.
+
+The [parent epic](../../../epic-student-notes-todos.md) and [parent architecture](../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md) establish a single-student Django/SQLite application on one host. The existing deterministic capture classifier remains unchanged: chatbot inference is a separate, explicitly approved local capability, not a replacement for capture classification. This design adds no hosted application service or remote AI provider.
+
+Story 5 must report exact parsing results for 100 varied English prompts and median ordinary prompt-to-answer time on a representative 4?8 GB RAM device. The PRD's ?98% parsing and under-five-second median remain provisional aspirations, not proven guarantees. Stories 6 and 7 do not proceed until the gate reports results and the user resolves any miss.
+
+## Codebase grounding
+
+The live app is a small Django monolith. [`Entry`](../../../../../organizer/models.py) already stores note/task/reminder bodies, task due time and completion, tags, and one optional list. [`ReminderSchedule`](../../../../../organizer/models.py) stores the one-to-one reminder schedule; [`reconcile_schedule`](../../../../../organizer/services/reminders.py) keeps it consistent. [`EntryEditForm`](../../../../../organizer/forms.py) already validates device-local task/reminder times, lead bounds, tags, and list membership. `OrganizerList` has case-insensitive name uniqueness; `Tag` currently has only a unique slug and name, and its migration seeds the fixed catalog.
+
+Keep the chatbot in `organizer`: Django renders and validates the chat surface, an organizer service calls the local runtime and maps validated intents to ORM reads or typed domain-service calls, and SQLite remains the sole application store. Do not query or mutate ORM state inside the model adapter. The reminder dispatcher can already stop a claimed schedule when it observes a non-sending state, but a push already accepted by the provider cannot be recalled. The current [requirements](../../../../../requirements.txt) do not include an Ollama SDK; use the local HTTP API with Python's standard library rather than adding an SDK solely for transport.
+
+## Story seam contracts
+
+| Surface | Contract |
+|---|---|
+| Chat page | `GET /chat/` renders the locally stored transcript and runtime state. A missing runtime is visible but does not prevent navigation elsewhere in the app. |
+| Submit question | CSRF-protected form `POST /chat/turn/` accepts one non-empty `message`. It creates a local pending turn, performs one bounded local inference request, stores a completed or failed state, then redirects to the chat page. |
+| Clear history | CSRF-protected `POST /chat/clear/` deletes all local chat turns and returns to an empty chat page. |
+| Inference adapter | Sends the current question and bounded recent successful turns to `http://127.0.0.1:11434/api/chat`; receives a non-streaming structured intent. The endpoint is fixed to loopback, not user-configurable. |
+| Query intent | Closed object with all seven keys required: `intent` (`query`, `clarify`, or `unsupported`), `kind` (`task`, `reminder`, or `any`), `date_window` (`today`, `tomorrow`, `this_week`, `next_week`, `overdue`, `upcoming`, or `all`), `task_state` (`open`, `completed`, or `all`, otherwise null), `reminder_state` (`scheduled`, `missed`, `cancelled`, or `all`, otherwise null), `keywords` (up to five strings of at most 80 characters each, empty when none), and `clarifying_question` (string of at most 300 characters or null). For `query`, state fields must match `kind` (task only, reminder only, or both for `any`). `clarify` requires a non-empty question; `unsupported` performs no lookup. Non-query intents require null filters and empty keywords. Unknown keys, invalid enum values, malformed JSON, or invalid field types fail closed. |
+| Query results | The organizer service translates only the validated enums and terms into bounded Django ORM filters over tasks and reminders. Task state maps to `Entry.completed_at`; reminder state maps to `ReminderSchedule.state` (`scheduled` means pending/sending/accepted). Task windows use `due_at`; reminder windows use `ReminderSchedule.appointment_at`. Calendar windows are calculated by application code in the device-local timezone; the model cannot supply SQL, ORM field names, object IDs, or arbitrary date expressions. |
+| Answer | The server formats the answer from retrieved database fields. It does not ask the model to invent or restate facts. No matches produce an explicit no-match answer; truncated result sets say they are partial. |
+
+The `keywords` and result-count limits are application constants, not model-selected values. **[ASSUMPTION: start with at most five keywords and 20 displayed results; Product/Engineering can revisit them after Story 5 usability evidence.]** A clarification or unsupported intent is a normal assistant turn and never queries or writes saved records.
+
+### Shared mutation lifecycle
+
+The model emits one closed, typed command per user request; it never emits database IDs, SQL, ORM field names, confirmation decisions, or executable tool calls. The application validates the command and resolves targets from the local database. A missing required detail creates a `needs_clarification` draft and no write. A target with zero matches produces a no-match response; multiple matches create a numbered `awaiting_selection` list from server-owned candidate IDs. Selection identifies only one of those stored candidates and is not confirmation for writes other than the explicitly requested task completion.
+
+For every write except a task completion explicitly requested by the student and resolved to one task (directly or by selecting one numbered candidate), the server constructs a deterministic preview from the validated proposal and current records, stores it as `awaiting_confirmation`, and displays explicit **Confirm** and **Cancel** controls bound to that proposal's opaque ID. A confirm POST can apply only that exact stored proposal; typing a general affirmative cannot confirm another or stale proposal. Clear history cancels pending proposals as well as deleting their linked turns.
+
+Before applying a target mutation, reload the target and compare a snapshot of all fields used in the proposal and preview (including reminder schedule state/times and current tags/list). If those fields changed after the preview, do not apply; show the current values and require a new confirmation. Apply the domain write and mark the proposal applied in one SQLite transaction. A retry of an already-applied or cancelled proposal is a no-op with an explicit result. Validation or database failures leave saved app data unchanged and are reported; they never become success-shaped assistant messages.
+
+Expose selection and approval only through CSRF-protected `POST /chat/actions/<uuid>/select/`, `POST /chat/actions/<uuid>/confirm/`, and `POST /chat/actions/<uuid>/cancel/` routes. Selection accepts a candidate option from that action's stored list, not an arbitrary `Entry` ID. Cancel is available for any unresolved draft; confirm is available only for `awaiting_confirmation`. The action UUID and its state bind the final approval to the exact preview.
+
+### Story 6 ? Task and reminder mutations
+
+| Command | Resolution and validation | Apply rule |
+|---|---|---|
+| Create task | Require a non-empty body/title. An omitted date stays `due_at = NULL`; parse any supplied wall time using the device's IANA timezone and reject invalid or ambiguous local times for clarification. | Show body and optional local due time; save an `Entry(kind=TASK)` only after confirmation. |
+| Create reminder | Require body and a specific appointment time; ask for the time if absent. Interpret in device-local timezone; default an omitted lead to 900 seconds and enforce the existing 300?2,592,000 second range. | Show body, appointment, timezone, and lead; in one transaction create the reminder `Entry` and reconcile its `ReminderSchedule` after confirmation. |
+| Edit task/reminder | Resolve only matching entries of the requested kind. Permit body changes and task due-time or reminder appointment/lead changes; omitted fields remain unchanged. | For ambiguous matches require a selection first; then summarize before/after fields and require confirmation. Reuse existing validation and `reconcile_schedule`. |
+| Complete task | Only an explicit completion request may target an incomplete task. Zero matches reports no match; multiple matches require a numbered selection. | Complete a sole match immediately; after the student selects one of several matches, complete that selected task without a second confirmation. Never complete reminders. |
+| Cancel reminder | Resolve a reminder and its schedule; multiple matches require selection. Cancellation changes schedule state only and keeps the `Entry`. | Pending/sending schedules get a cancellation preview and require confirmation. If a send is already in flight, it may still reach the provider. An accepted, missed, or already-cancelled schedule has no cancellable future dispatch; report its state without claiming a change. |
+| Delete entry | Resolve the requested note/task/reminder; multiple matches require selection. | Require explicit confirmation for every deletion. Delete the `Entry`; its one-to-one reminder schedule is removed by the existing cascade. |
+
+For edits, distinguish an omitted field (leave unchanged) from an explicitly cleared optional task due time. A reminder must always have a specific appointment time; chatbot actions do not convert an item's kind. For a reminder edit/create, a missing appointment time blocks the proposal; a missing lead uses the PRD's 15-minute default and the preview shows it. Ambiguous or nonexistent daylight-saving wall times require clarification rather than choosing a fold or normalizing the time silently. Recheck a completion target inside the apply transaction; it must still be incomplete and uniquely match the request, or be the still-valid selected candidate. A uniquely resolved completion remains the sole write exception to confirmation.
+
+### Story 7 ? Notes, tags, and lists
+
+| Command | Resolution and validation | Apply rule |
+|---|---|---|
+| Create note | Require non-empty note content; store it as `Entry(kind=NOTE, body=...)`. | Show the exact note body and require confirmation before insert. |
+| Search notes | Use a separate closed `search_notes` intent with one non-empty phrase (at most 2,000 characters); search only `Entry(kind=NOTE)` by case-insensitive body substring, capped at 20 results. | Read-only; no confirmation or mutation. Empty/incomplete queries clarify; answers contain only matching database records. |
+| Apply predefined tag | Resolve the tag by exact normalized slug/name from the seeded catalog, and resolve the target entry by kind and content. | Add the tag without replacing existing tags; show the tag and target and require confirmation. |
+| Create/apply course tag | Accept only a tag explicitly identified as course-specific; validate name (?80 characters) and normalized slug (?50 characters). Reuse an existing course tag; never overwrite or reclassify a predefined tag on collision. | In one confirmed transaction create the course-scoped tag if absent and add it to the selected entry. |
+| Create list | Validate a non-empty name within 100 characters and check the existing case-insensitive uniqueness constraint. | Show the name and require confirmation before insert; a duplicate asks for a different name. |
+| Assign/remove list membership | Resolve one item and an existing list (for assignment); show current and proposed membership. | Require confirmation. Assignment replaces the item's existing list; removal sets the nullable FK to null. The existing model enforces at most one list per entry. |
+
+List rename/delete and tag deletion/renaming are not chatbot commands in this release. Existing tags are additive: chatbot tagging does not remove other tags, and tag removal is not a Story 7 command. For a compound request, ask the student to choose one operation; create only one action per initiating turn, then handle any remaining operation in a later turn with its own confirmation.
+
+## Data schema and migrations
+
+Additive `organizer` migrations extend the Story 5 transcript with pending mutation proposals and distinguish course-specific tags from the fixed catalog.
+
+`ChatTurn` stores the conversation:
+
+| Field | Type / behavior |
+|---|---|
+| `id` | Django primary key |
+| `user_text` | Required local prompt text |
+| `assistant_text` | Nullable answer; absent for pending and failed turns |
+| `status` | `pending`, `complete`, or `failed` |
+| `failure_code` | Nullable, non-sensitive code such as `runtime_unavailable`, `timeout`, or `invalid_output` |
+| `model_id` | Model identifier used for a completed inference; prompt/answer content is not written to server logs |
+| `created_at` | Turn start timestamp |
+| `completed_at` | Nullable completion timestamp |
+
+Use database constraints so a pending turn has no answer or failure code, a completed turn has an answer and completion time, and a failed turn has a failure code and completion time. Order turns by `(created_at, id)`. No `user_id` is needed for the single-student, no-login prototype. **[ASSUMPTION: keep one transcript rather than introducing multiple named conversations; retain it until the student clears it, with no automatic expiry. Product/Engineering revisits this only if multi-threading or automatic retention becomes a requirement.]**
+
+Add `ChatAction` only for an untrusted mutation command after it has been schema-validated; read-only queries and note searches use their query services directly:
+
+| Field | Type / behavior |
+|---|---|
+| `id` | Opaque UUID used by selection, confirmation, and cancellation controls |
+| `source_turn` | One-to-one FK to the initiating `ChatTurn`, unique to make replayed submissions idempotent |
+| `action_kind` | Closed allowlist: `create_task`, `create_reminder`, `edit_task`, `edit_reminder`, `complete_task`, `cancel_reminder`, `delete_entry`, `create_note`, `apply_predefined_tag`, `create_and_apply_course_tag`, `create_list`, `assign_list`, `remove_list`; never a model-provided method or ORM path |
+| `payload` | JSONField containing the validated typed DTO; editable only while clarification is in progress, immutable once previewed |
+| `status` | `needs_clarification`, `awaiting_selection`, `awaiting_confirmation`, `applied`, `cancelled`, or `failed` |
+| `candidate_entry_ids` | Server-generated list of candidate IDs for ambiguity resolution; never accepted from model output |
+| `target_entry` | Nullable FK to `Entry` with `SET_NULL`; set only after validating a stored candidate |
+| `target_list` | Nullable FK to `OrganizerList` with `SET_NULL`; set only after resolving a list name in application code |
+| `target_snapshot` | Nullable JSONField of relevant current values used to detect changes before confirmation, including target list identity/name and current tag/list membership |
+| `created_at`, `updated_at`, `completed_at` | Proposal lifecycle timestamps |
+
+Use choices plus database constraints for valid action states and required state data: pending states have no `completed_at`; applied, cancelled, and failed states do. The proposal is local application state, not executable output. Clearing `ChatTurn` rows cascades to their `ChatAction`; there is no separate cloud or browser store.
+
+Extend `Tag` with a `scope` choice of `predefined` or `course`, defaulting existing rows to `predefined`. Keep the existing unique slug and many-to-many entry relation. No `Course` entity exists or is introduced: the scope records that this user-created label is a chatbot-authorized course-specific tag, not a new tag category.
+
+Migration order: add `Tag.scope` with all current catalog rows classified as predefined; create `ChatAction`; preserve existing `Entry`, `ReminderSchedule`, and tag relations. Use a single `transaction.atomic` apply boundary for the action transition and domain write. A failed operation rolls back both; surface the failure and leave a retryable proposal only when its saved target/payload still validates. Schema rollback must be treated as potentially losing proposal state or course-tag provenance; back up the local database first.
+
+Persist the pending row in a short SQLite transaction before inference; never hold a database transaction while the model runs. On success, update that same row with the answer and completion state. On timeout, missing model, runtime error, or invalid output, mark it failed and retain the user's prompt with a stable failure code. The page renders a controlled explanation rather than a traceback. If clear is submitted while inference is in progress, a late response must not recreate a deleted turn.
+
+If the Django process stops before finalizing a turn, the page marks stale pending turns failed with `inference_interrupted` after the request timeout plus a short grace period. The migration must not alter or rewrite `Entry`, `ReminderSchedule`, or existing app data. Clearing chat deletes only `ChatTurn` rows. Reversing the additive migration drops the transcript table and therefore loses chat history; back up the local database before a rollback if that history matters.
+
+## Component and state flows
+
+```mermaid
+sequenceDiagram
+    actor Student
+    participant Page as Django chat page
+    participant DB as Local SQLite
+    participant Service as Chat service
+    participant Model as Ollama on loopback
+    participant Query as Organizer ORM query
+
+    Student->>Page: Submit question
+    Page->>DB: Save pending local turn
+    Page->>Service: Parse question
+    Service->>Model: POST structured-output request
+    alt Runtime unavailable, timeout, or invalid response
+        Model-->>Service: Error or unusable output
+        Service->>DB: Mark turn failed with error code
+        Page-->>Student: Explain local failure; no lookup or write
+    else Valid query intent
+        Model-->>Service: Validated query intent
+        Service->>Query: Read matching tasks/reminders
+        Query-->>Service: Matching local records
+        Service->>DB: Save deterministic, record-grounded answer
+        Page-->>Student: Show answer and saved transcript
+    else Clarification or unsupported request
+        Model-->>Service: Clarify or unsupported intent
+        Service->>DB: Save controlled response
+        Page-->>Student: Ask clarification or explain scope
+    end
+```
+
+```mermaid
+stateDiagram-v2
+    [*] --> Parsed: validated typed command
+    Parsed --> NeedsClarification: required field missing
+    NeedsClarification --> Parsed: student supplies detail
+    Parsed --> AwaitingSelection: several targets
+    AwaitingSelection --> AwaitingConfirmation: selected target, write needs approval
+    AwaitingSelection --> Applied: selected completion target
+    Parsed --> AwaitingConfirmation: one target or create, write needs approval
+    Parsed --> Applied: explicit completion, exactly one task
+    AwaitingConfirmation --> Applied: confirm exact proposal and snapshot unchanged
+    AwaitingConfirmation --> Cancelled: cancel exact proposal
+    AwaitingConfirmation --> Failed: stale target or invalidated proposal
+    Applied --> [*]
+    Cancelled --> [*]
+    Failed --> [*]
+```
+
+`POST /chat/actions/<uuid>/select/` accepts only an option index in that action's stored candidate list. `POST /chat/actions/<uuid>/confirm/` and `/cancel/` are CSRF-protected and accept only an action in the corresponding pending state. Confirm applies the validated payload, compares its target snapshot, and changes action state plus the domain record in one transaction. Duplicate, stale, or mismatched action IDs do not apply a write. Clarification replies are bound to their specific draft action and never constitute confirmation.
+
+The model call is synchronous and non-streaming for Stories 5?7; a bounded request timeout returns control with an explicit failure. **[ASSUMPTION: Product/Engineering starts with a 15-second request timeout; the median target remains under five seconds, and benchmark evidence may justify changing this ceiling.]** A failed turn is visible in history but is excluded from subsequent model context. Full transcript remains browsable; send only the most recent two completed exchanges as context, set Ollama `num_ctx` to 4096, and bound each sent message to 600 characters. Older turns are not summarized or silently deleted. **[ASSUMPTION: Product/Engineering reviews the two-exchange context and 2,000-character current-message limit against the Story 5 benchmark; these are feasibility settings, not product guarantees.]**
+
+## AI and probabilistic boundaries
+
+### Runtime and candidate model
+
+Use the installed Ollama runtime and its local `/api/chat` endpoint. The first benchmark candidate is `qwen3:1.7b`, requested by the user. The Ollama model page currently identifies its quantization as Q4_K_M and download size as about 1.4 GB; this is model-file size, not a claim about peak RAM. The candidate is not the final release model until it passes the Story 5 benchmark on a representative device.
+
+Use a fixed non-streaming structured-output schema, temperature zero, `num_ctx` 4096, and a bounded output size suitable for the intent object. The runtime adapter uses standard-library HTTP with connect/read timeouts and rejects non-loopback endpoints. Reject current messages over 2,000 characters; cap prior messages sent as context to 600 characters each. Do not auto-download a model during a chat request; if the selected model is absent, show setup guidance and leave manual flows available. Record the Ollama version and exact model digest in benchmark evidence so results can be reproduced.
+
+### Validation and trust boundary
+
+Ollama's structured-output mode constrains response shape but does not establish semantic correctness. Parse the response as JSON and validate it again in application code against the closed intent contract above. Reject extra properties, invalid values, oversized keyword/question fields, invalid date-window enums, empty required fields, and unusable output. No automatic repair retry and no permissive fallback to free-form text.
+
+Stories 6 and 7 use a separate closed command DTO with one `action_kind` per mutation request and action-specific allowlisted fields. It may contain user-supplied body text, a local date/time, a lead duration, and tag/list names; it never contains target primary keys. The application resolves records, assigns candidate IDs, validates field bounds, and converts local wall times to aware instants. Missing/ambiguous values produce clarification. Model output can only create or update a pending `ChatAction`; an allowlisted domain service is the only writer. Read-only note search uses its own closed `search_notes` DTO with one bounded phrase and no target IDs or mutation fields; the application applies it only to note bodies, caps results at 20, and formats the response from saved records. Note bodies are not sent back to the model as inference context.
+
+| Capability / service | Data scope | Side effect | Auth & target gate | Approval / idempotency |
+|---|---|---|---|---|
+| Query saved items | Tasks and reminders | Read only | Local single-student app; filters and targets resolved by ORM | No confirmation; deterministic answers from matched records |
+| Search notes | Note entries | Read only | Local single-student app; query restricted to note kind | No confirmation; answer from database records |
+| Create/edit task or reminder | One `Entry` and, for reminders, its one `ReminderSchedule` | Create or update | Local same-origin CSRF; typed DTO and target resolved by server | Confirm exact preview; one transaction and one-use action ID |
+| Complete task | One incomplete task | Set `completed_at` | Explicit request; server resolves one target or stored candidate | Immediate for one unique match; selection then immediate for multiple; action ID prevents replay |
+| Cancel reminder | One reminder schedule | Change schedule state; keep `Entry` | Local same-origin CSRF; schedule re-fetched at confirmation | Confirm pending/sending schedule; report if dispatch is in flight or already terminal |
+| Delete entry | One note/task/reminder | Delete entry and cascading schedule | Local same-origin CSRF; target resolved by server and revalidated | Explicit confirmation; one transaction and one-use action ID |
+| Create/search note | Note entries | Create or read | Local single-student app; creation validates body, search restricted to note kind | Create requires exact preview confirmation; search is read-only |
+| Apply/create course tag | One entry and existing/new tag | Add M2M relation; optionally create scoped tag | Local same-origin CSRF; tag lookup/slug and target resolved by server | Confirm tag plus target; create-and-apply is one transaction |
+| Create/assign/remove list | One list and one entry | Create list or update nullable list FK | Local same-origin CSRF; unique name and target/list resolved by server | Confirm exact change; replacing membership shows old and new list |
+
+No separate per-user or tenant check applies in this single-student, no-login app; the Django same-origin/CSRF boundary and loopback deployment assumption remain in force. The model has no direct tool capability, and malicious instructions embedded in entry/note text cannot alter this allowlist or bypass the approval routes.
+
+### Local-only processing and safe degradation
+
+Chat pages and stored turns remain in the local Django application and SQLite database. The Django adapter may call only loopback Ollama; browser code never calls the model directly. Configure Ollama's `disable_ollama_cloud: true` setting (or `OLLAMA_NO_CLOUD=1`) and restart the runtime. Do not use cloud model identifiers, hosted APIs, cloud fallback, telemetry containing prompt/response content, or remote request logging. Model download/update traffic is installation/maintenance traffic and must never include user chat content. Keep Ollama bound to loopback; do not expose this development app or Ollama API to the network.
+
+When Ollama is stopped, the model is missing, a request times out, or output fails validation, store a failed turn and show a specific local-runtime or invalid-response message. Do not retry through a cloud provider, synthesize a data answer, or run a database write. The chatbot may be unavailable, but quick capture, Inbox, Today/Upcoming, reminders, and organization remain usable without it.
+
+### Verification and feasibility gate
+
+- Unit tests use a fake local-model adapter; no test requires Ollama or sends prompts externally.
+- Cover valid structured intents, every invalid/extra-field response, clarify/unsupported intents, empty and non-empty retrieval, local-time date windows, and result truncation.
+- Simulate connection refusal, missing model, timeout, malformed JSON, and invalid schema; each must save an explicit failed turn and make no saved-item mutation.
+- Verify clear-history removes transcript rows, and a late inference result cannot recreate a cleared turn.
+- The 100-prompt Story 5 benchmark reports exact field-level parsing accuracy and median prompt-to-complete-answer latency on a representative 4?8 GB RAM device. An unambiguous prompt passes only when every expected filter is exact; an ambiguous/incomplete prompt passes only when it asks for clarification and performs no lookup or write.
+- Stories 6/7 tests cover clarification and zero/one/many target resolution, selection restricted to displayed candidates, exact-preview confirmation, confirmation replay, stale-target changes, and transaction rollback with no partial writes.
+- Verify unique task completion is immediate, ambiguous completion requires selection only, every other write requires confirmation, cancellation retains the reminder, deletion removes its schedule, and manual edit flows remain unchanged.
+- Verify note creation/search, fixed-tag application, course-tag collision/reuse behavior, list-name uniqueness, confirmed membership replacement/removal, and at-most-one list membership. Assert zero unauthorized mutations for every Story 6/7 path.
+- Repeat exact parsing measurements for task/reminder actions before Story 6 and organization actions before Story 7; the Story 5 gate alone does not certify their new command schemas.
+- Report model and Ollama versions/digest, device RAM/CPU/GPU, context settings, prompt set, failures, and latency distribution. If either provisional PRD aspiration misses, stop before Stories 6 and 7 and return the trade-off to the user.
+- Record only aggregate timing, model identifier, and error code in diagnostics; never log chat text or retrieved record content.
+
+## Invariants and decisions
+
+The parent architecture currently runs through AD-8; these chatbot decisions continue its numbering.
+
+### AD-9 ? Ollama local runtime and candidate
+- **Binds:** E02-FR-01, E02-FR-08, and Story 5's representative-device gate.
+- **Prevents:** Adding a hosted inference dependency or treating a model-file size as proof of device feasibility.
+- **Rule:** Use Ollama's loopback HTTP API. Benchmark `qwen3:1.7b` first, but do not designate it the release model unless the Story 5 gate passes; record exact runtime/model versions and digest.
+- **Why:** Reuses a local runtime with a small quantized candidate while preserving the PRD's model-selection gate.
+- [ADOPTED]
+
+### AD-10 ? SQLite transcript and explicit clearing
+- **Binds:** E02-FR-01 and Story 5's resume/clear-history requirements.
+- **Prevents:** Cloud-synced or ephemeral-only chat history and changes to existing note/task persistence.
+- **Rule:** Store ordered chat turns in a new `organizer.ChatTurn` table in the existing SQLite database. Retain the full local transcript until the student clears it; clear only chat turns.
+- [ADOPTED]
+
+### AD-11 ? Structured, read-only intent
+- **Binds:** E02-FR-08 and the no-invented-answer rule.
+- **Prevents:** Treating model output as SQL, a Django query, or an executable action.
+- **Rule:** Accept only a closed structured intent validated in application code. Story 5 can query saved tasks/reminders only; code applies the validated filters and formats answers from matched records.
+- [ADOPTED]
+
+### AD-12 ? No-cloud processing
+- **Binds:** E02-FR-01 and the child PRD's local-only invariant.
+- **Prevents:** Cloud inference, remote fallback, and inadvertent prompt forwarding.
+- **Rule:** Restrict the adapter to loopback Ollama, disable Ollama cloud features, keep the runtime bound to loopback, and never send chat content to a remote model or remote logs.
+- [ADOPTED]
+
+### AD-13 ? Fail closed when inference is unavailable
+- **Binds:** E02-FR-01, E02-FR-08, and zero unauthorized mutations.
+- **Prevents:** Silent success-shaped answers, guessed facts, or writes after model/runtime failure.
+- **Rule:** Persist the user turn locally, record a failed status and safe error code, explain the failure, do no lookup/write from unusable output, and keep the manual app flows available. Never cloud-fallback.
+- [ADOPTED]
+
+### AD-14 ? Explicit approval and deterministic target selection
+- **Binds:** E02-FR-02 through E02-FR-07 and the zero-unauthorized-mutations target.
+- **Prevents:** Applying a guessed target, treating target selection as write approval, or allowing a general affirmative to confirm an unrelated proposal.
+- **Rule:** Resolve targets only in application code. Zero matches performs no action; multiple matches require a server-generated choice before proceeding. Require a confirmation bound to the exact preview for every write except explicit completion of one uniquely matched task; after selecting among multiple completion matches, no second confirmation is required.
+- [ADOPTED]
+
+### AD-15 ? One-shot validated mutation transactions
+- **Binds:** E02-FR-02 through E02-FR-07 and zero unauthorized mutations.
+- **Prevents:** Model output directly changing application data, duplicate confirmations, stale edits, and partial writes across related records.
+- **Rule:** Persist one typed `ChatAction` per initiating turn. Revalidate its target snapshot at apply time, then perform the action and mark it applied in the same SQLite transaction. Reuse existing domain services for schedule reconciliation; failed validation or persistence leaves domain data unchanged.
+- [ADOPTED]
+
+### AD-16 ? Scoped course-specific tags
+- **Binds:** E02-FR-06 and the parent tag catalog rules.
+- **Prevents:** Arbitrary custom-tag categories or chatbot changes to seeded tags.
+- **Rule:** Add `Tag.scope` (`predefined` or `course`) with existing tags defaulting to predefined. Chat may apply a predefined tag or create/apply a course tag only after confirmation; slug collisions never reclassify or overwrite a predefined tag. This child decision requires parent AD-7 alignment before Story 7 implementation.
+- [PENDING PARENT ALIGNMENT]
+
+### AD-17 ? Reminder cancellation preserves item and delivery truth
+- **Binds:** E02-FR-05 and the parent reminder schedule lifecycle.
+- **Prevents:** Deleting a reminder when only its schedule was cancelled or promising withdrawal of an already accepted/in-flight push.
+- **Rule:** Confirm and cancel only pending/sending schedules, retaining the `Entry`. An in-flight push may still arrive; accepted, missed, or already-cancelled schedules are reported as terminal without claiming that a future dispatch was stopped.
+- [ADOPTED]
+
+The parent and child sources define no formal `OKR-N`/`INV-N` identifiers or Passable/Good bands, so this companion binds decisions to the existing `E02-FR` requirements and the measurable targets actually stated in the PRD: at least 98% parsing accuracy over 100 prompts, median ordinary response below five seconds on a representative 4?8 GB device, and zero unauthorized mutations. The accuracy and latency values remain provisional until measured; repeat parsing checks for each new action schema. No decision relaxes those gates or the local-only invariant. All Story 6/7 writes remain behind validated, target-bound contracts; only explicit completion of one matching task bypasses confirmation.
+
+## Stack
+
+| Component | Choice |
+|---|---|
+| Application | Existing Django app and `organizer` application |
+| Data | Existing SQLite database via Django ORM and additive migrations; `JSONField` for validated action payload/snapshots |
+| Model runtime | Ollama local server, loopback only |
+| Initial model candidate | `qwen3:1.7b`; Q4_K_M, approximately 1.4 GB download per current Ollama library listing; pending benchmark |
+| Runtime transport | Python standard-library HTTP client to Ollama `/api/chat`; no new SDK dependency |
+| Output format | Ollama JSON Schema structured output, followed by strict application validation |
+| UI | Existing Django templates and CSRF-protected form posts; confirmation/selection bound to proposal IDs |
+
+The Ollama model library and API are rolling references; deployment records the concrete runtime/model digest used for the feasibility result.
+
+## Spine impact and deferred
+
+- No cross-epic or external API contract is introduced; no parent contract index exists.
+- Parent AD-4 remains the deterministic quick-capture classifier; this local chatbot is a separate product-approved inference path.
+- The [parent architecture's AD-7](../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md) describes fixed tags, while the child PRD permits chatbot-created course-specific tags. Amend AD-7 before implementing Story 7; this companion now defines the additive `Tag.scope` contract without editing the parent architecture.
+- Story 5 owns chat retrieval, history, clearing, model availability, and the feasibility benchmark. [Story 6](../../story-create-and-safely-manage-tasks-and-reminders.md) and [Story 7](../../story-organize-notes-tags-and-lists-in-chat.md) own the separate mutation and organization commands defined here.
+- The test device and feasibility report remain a human-provided gate. If targets miss, do not advance Stories 6/7 without the product trade-off required by the PRD.
+
+## Open questions
+
+- **Feasibility device and result:** Which representative 4?8 GB RAM device will be used, and does `qwen3:1.7b` meet the provisional accuracy and median-latency aspirations there? Owner: Product/Engineering per the child PRD; resolve in Story 5 before Stories 6 and 7.
+
+## References
+
+- [Local chatbot PRD](../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md)
+- [Story 5: Ask and retrieve using a local chatbot](../../story-ask-and-retrieve-using-a-local-chatbot.md)
+- [Story 6: Create and safely manage tasks and reminders](../../story-create-and-safely-manage-tasks-and-reminders.md)
+- [Story 7: Organize notes, tags, and lists in chat](../../story-organize-notes-tags-and-lists-in-chat.md)
+- [Parent Django and SQLite architecture](../../../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md)
+- [Ollama qwen3:1.7b library page](https://ollama.com/library/qwen3:1.7b)
+- [Ollama chat API](https://docs.ollama.com/api/chat)
+- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs)
+- [Ollama local FAQ: cloud controls, context, and loopback binding](https://docs.ollama.com/faq)
diff --git a/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
new file mode 100644
index 0000000..98369a7
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
@@ -0,0 +1,170 @@
+---
+title: "Local AI chatbot for notes and todos"
+template: prd-epic
+version: 1.1.0
+status: final
+created: "2026-12-09"
+updated: "2026-12-09"
+sources:
+  - _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
+  - _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
+  - _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md
+  - organizer/models.py
+  - organizer/forms.py
+  - organizer/queries.py
+  - organizer/views.py
+  - organizer/services/classification.py
+---
+
+# Local AI chatbot for notes and todos
+
+## Table of Contents
+
+- [Context](#context)
+- [Journeys and flows](#journeys-and-flows)
+- [Requirements](#requirements)
+- [Rules, edge cases and failure modes](#rules-edge-cases-and-failure-modes)
+- [Instrumentation](#instrumentation)
+- [Seams](#seams)
+- [Product specifics](#product-specifics)
+- [Changes to the parent](#changes-to-the-parent)
+- [Chunky story slice map](#chunky-story-slice-map)
+- [Open questions](#open-questions)
+
+## Context
+
+This child epic extends the [Student notes and todos epic](../../../epic-student-notes-todos.md) with a separate local chatbot alongside quick capture. It supports natural-language task/reminder management, notes, tags and lists, plus questions about saved tasks and reminders. It inherits the single-student Django/SQLite foundation and parent contracts for device-local appointments (E01-FR-04 and E01-FR-05), predefined tags with course-specific additions (E01-FR-06), and mixed-type lists (E01-FR-08).
+
+First-release scope includes local inference, clearable local chat history, task/reminder creation and management, note creation/search, tag actions, and list creation/membership. Cloud AI, voice, multi-user sharing, long-note summaries, and recurrence are out of scope. The target is zero unauthorized mutations; a task may be completed immediately only after an explicit request with exactly one match.
+
+The primary outcome is correctly managing tasks and reminders. Initial aspirations are at least 98% parsing accuracy and ordinary responses under five seconds, benchmarked on a representative device with 4?8 GB of RAM. Both targets remain provisional until the local-model feasibility test; if either is missed, pause before Stories 2 and 3 and ask the user to choose a trade-off.
+
+## Journeys and flows
+
+### E02-UJ-1 ? Create or manage a task or reminder
+
+Situation: A student starts on the separate chatbot page to capture or manage an action.
+
+1. The student enters a natural-language request, such as "I have to go shopping tomorrow at 4 p.m." The chatbot proposes a task titled "shopping," due tomorrow at 4 p.m. (E02-FR-02).
+2. The chatbot interprets dates and times in the device-local timezone, leaves a task undated when no date is stated, asks for a reminder's specific appointment time when missing, and uses the 15-minute default lead when omitted (E02-FR-02, E02-FR-03).
+3. If an edit, completion, reminder cancellation, or deletion matches multiple items, the chatbot shows a numbered list; the student chooses the intended item before it proceeds (E02-FR-04, E02-FR-05).
+4. For a creation, edit, or reminder cancellation, the chatbot shows a summary of the title, date and time, lead when relevant, and applicable tags, then waits for confirmation. If exactly one task matches, the chatbot marks it complete immediately after the student's request; deletion requires explicit confirmation (E02-FR-02, E02-FR-03, E02-FR-04, E02-FR-05).
+5. The app validates and saves the confirmed change, and the chatbot reports the result (E02-FR-02, E02-FR-03, E02-FR-04, E02-FR-05).
+
+### E02-UJ-2 ? Find information about saved items
+
+Situation: A student opens the chatbot to check what is already saved.
+
+1. The student asks about saved tasks or reminders, for example, what is due tomorrow (E02-FR-08).
+2. The chatbot retrieves matching app records and presents an answer grounded in those records (E02-FR-08).
+3. If there is no match, the chatbot says so instead of inventing an answer. The conversation remains in local history for later resumption, and the student can clear that history (E02-FR-01, E02-FR-08).
+
+### E02-UJ-3 ? Organize notes, tasks, and reminders
+
+Situation: A student opens the chatbot to find or organize saved study material and action items.
+
+1. The student asks to create or search a note, apply a tag, create a list, or change an item's list membership (E02-FR-06, E02-FR-07).
+2. The chatbot uses a predefined tag or proposes a course-specific tag, identifies the target item, and shows numbered choices when multiple items match (E02-FR-06, E02-FR-07).
+3. Before a write, the chatbot shows the proposed note, tag, or list change and waits for confirmation (E02-FR-06, E02-FR-07).
+4. The app saves the confirmed change and the chatbot reports the result. List creation and item assignment/removal are supported; list renaming/deletion is out of scope (E02-FR-06, E02-FR-07).
+
+## Requirements
+
+- **E02-FR-01 ? Local chatbot page:** The student can open a chatbot page separate from quick capture and use a local AI model. The chatbot retains conversation history locally and offers a way to clear it. If the model is unavailable, the app explains the failure and keeps the existing manual flows usable.
+- **E02-FR-02 ? Create tasks:** The student can describe a task in natural language and receive a proposed task title and optional due date/time. If no date is provided, the task remains undated. The app saves the task only after the student confirms the summary.
+- **E02-FR-03 ? Create reminders:** The student can describe a reminder in natural language. The chatbot asks for a specific appointment time when none is provided, interprets dates/times in the device-local timezone, uses a 15-minute lead when none is stated, and includes that lead in the confirmation summary. The reminder is saved only after confirmation.
+- **E02-FR-04 ? Edit existing items:** The student can ask the chatbot to edit an existing task or reminder. If several items match, the chatbot shows a numbered list and asks which item to change. Before saving, it summarizes the proposed changes and waits for confirmation.
+- **E02-FR-05 ? Complete, cancel, or delete items:** The student can ask the chatbot to complete a task, cancel a reminder schedule while keeping its item, or delete an item. If only one task matches, the chatbot marks it complete immediately after the student's request; ambiguous matches require selection; reminder cancellation requires confirmation; deleting any item requires explicit confirmation.
+- **E02-FR-06 ? Tag items:** The student can apply existing predefined tags and create course-specific tags through the chatbot. Other custom tags cannot be created. Before saving a tag change or creating a course tag, the chatbot summarizes the change and waits for user confirmation.
+- **E02-FR-07 ? Create notes and manage lists:** The student can create or search notes, create lists, assign items to lists, and remove items from lists. Before each write, the chatbot summarizes the change and waits for user confirmation. Renaming or deleting lists is not supported in this release.
+- **E02-FR-08 ? Answer questions from saved data:** The student can ask questions about saved tasks and reminders. The chatbot answers from matching app records and indicates when no matching information is available rather than inventing an answer.
+
+The requirements above cover the three journeys: E02-UJ-1 (create/manage), E02-UJ-2 (retrieve), and E02-UJ-3 (organize).
+
+## Rules, edge cases and failure modes
+
+| Case | Expected behavior |
+|---|---|
+| Task without date | Save as an undated to-do; do not guess a deadline. |
+| Reminder without time | Ask the user to provide a specific time; do not assume one. |
+| Ambiguous or incomplete request | Ask a clarifying question and do not write until the needed details are clear. |
+| Multiple matches for update, completion, cancellation, or deletion | Show a numbered list and ask the user to choose the target. |
+| Unique completion match | Mark the task complete without an extra confirmation. |
+| Delete | Require explicit confirmation. |
+| Cancel reminder | Cancel the notification schedule but keep the reminder item; confirm the schedule change. |
+| Omitted reminder lead | Use the existing 15-minute default and include it in the confirmation summary. |
+| Invalid or unusable model response | Show an explicit error and preserve saved data; do not infer missing fields or perform a write. |
+| Local model unavailable | Show an explicit error and keep the rest of the app usable. |
+
+## Instrumentation
+
+| Measure | Evidence and evaluation | Owner |
+|---|---|---|
+| Parsing accuracy | Evaluate 100 varied English prompts against expected structured intent and fields. An unambiguous prompt passes only when every expected field is exact; an ambiguous or incomplete prompt passes only when the chatbot asks for clarification and performs no write. Initial aspiration: at least 98%. | Product/Engineering (unassigned); report results from the Story 1 feasibility benchmark. |
+| Response time | Record prompt-to-complete-answer time for ordinary requests on a representative low-end device. Initial aspiration: median under five seconds. | Product/Engineering (unassigned); report results from the Story 1 feasibility benchmark. |
+| Unauthorized mutations | Verify that task/reminder creations and edits, note creation, tag/list changes, reminder cancellations, and deletions follow their confirmation rules, while a task with one match is completed immediately after the user's explicit request. Target: zero unauthorized mutations. | Engineering (unassigned); verify each write path in Stories 2 and 3. |
+
+## Seams
+
+| Other side | Contract | Owner | Availability behavior |
+|---|---|---|---|
+| Existing Django app and SQLite data | Chatbot actions operate on the same saved entries, tags, lists, and reminder schedules as the manual UI. | Product/Engineering (unassigned) | Existing manual app flows remain usable if chatbot inference fails. |
+| Local model runtime | Interpret chat requests locally; user content and chat history do not go to a cloud AI service. | Product/Engineering (unassigned) | Show an explicit error and do not perform an unconfirmed action when the model is unavailable. |
+
+## Product specifics
+
+### Local AI behavior
+
+The model used by E02-FR-01 must run locally; user content and chat history must not be sent to a cloud AI service. The app validates structured intent and fields before any write; model output alone never saves or deletes data. If inference is unavailable, the app shows an explicit error and performs no unconfirmed action.
+
+### Device constraints and feasibility
+
+The initial target class is devices with 4?8 GB of RAM. The current development laptop may be used for preliminary smoke tests only; the feasibility gate requires a representative device in the target class. Measure parsing accuracy and median response time before selecting a model or treating the ?98% and under-five-second aspirations as release thresholds.
+
+## Changes to the parent
+
+The [parent PRD](../../../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md) adds the separate chatbot page, high-level capabilities, local-only processing and history, the low-end-device feasibility gate, and course-specific tag allowance. The [epic ticket](../../../epic-student-notes-todos.md) adds R8 and the feasibility gate; the [organization story](../../../tickets/story-organize-items-with-tags-and-lists.md) now permits chatbot-created course tags while other tags remain predefined. No sibling epic or parent contract index changed. Architecture decision AD-7 is flagged for update before implementation.
+
+## Chunky story slice map
+
+### Story 1 ? Ask and retrieve using a local chatbot
+
+The student opens the chatbot, asks questions about saved tasks and reminders, resumes or clears local conversation history, and receives database-grounded answers while the ordinary app remains usable if local inference is unavailable. This story tests whether a local model can meet the provisional quality and response-time targets on a device with 4?8 GB of RAM. If it cannot, pause for a product decision before Stories 2 and 3.
+
+Delivers E02-UJ-2 and the chatbot entry and history beats from E02-UJ-1.
+
+### Story 2 ? Create and safely manage tasks and reminders
+
+The student creates tasks and reminders from natural language, edits existing items, completes uniquely identified tasks, cancels reminder schedules, or deletes items with the defined clarifications, summaries, and confirmations.
+
+Delivers E02-UJ-1.
+
+### Story 3 ? Organize notes, tags, and lists in chat
+
+The student creates and searches notes, applies predefined or course-specific tags, creates lists, and assigns or removes entries from lists.
+
+Delivers E02-UJ-3.
+
+Stories 2 and 3 build on the local chatbot and inference foundation from Story 1.
+
+### 100% FR Coverage Matrix
+
+| Requirement or measure | Owning story |
+|---|---|
+| E02-FR-01 ? Local chatbot page and history | Story 1 |
+| E02-FR-02 ? Create tasks | Story 2 |
+| E02-FR-03 ? Create reminders | Story 2 |
+| E02-FR-04 ? Edit existing items | Story 2 |
+| E02-FR-05 ? Complete, cancel, or delete items | Story 2 |
+| E02-FR-06 ? Tag items | Story 3 |
+| E02-FR-07 ? Create notes and manage lists | Story 3 |
+| E02-FR-08 ? Answer questions from saved data | Story 1 |
+| ?98% parsing accuracy | Story 1 feasibility benchmark; repeat against Story 2's task/reminder parser |
+| Zero unauthorized mutations | Stories 2 and 3 |
+| Under-five-second ordinary response time | Story 1 benchmark; recheck after Stories 2 and 3 |
+
+Coverage: all eight FRs and all three measures are assigned; none are uncovered.
+
+## Open questions
+
+- **E02-OQ-1 ? Low-end feasibility:** Can a local model meet the provisional parsing and median response-time targets on a representative device with 4?8 GB of RAM? The test device still needs to be selected; the current development laptop is for preliminary smoke tests only. Owner: Product/Engineering (unassigned). Resolve in Story 1 before proceeding with Stories 2 and 3; if not, return to the user to choose a trade-off. Blocks model selection and Stories 2 and 3 (E02-FR-02 through E02-FR-07).
diff --git a/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/.working/chatbot-page.html b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/.working/chatbot-page.html
new file mode 100644
index 0000000..1656793
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/.working/chatbot-page.html
@@ -0,0 +1,516 @@
+<!doctype html>
+<html lang="en">
+<head>
+  <meta charset="utf-8">
+  <meta name="viewport" content="width=device-width, initial-scale=1">
+  <meta name="description" content="Interactive Study Ledger local chatbot page prototype.">
+  <title>Chat ? Study Ledger prototype</title>
+  <style>
+    /* Governing contracts: parent DESIGN.md and the chatbot EXPERIENCE.md. */
+    :root {
+      color-scheme: light;
+      font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif;
+      color: #282d29;
+      background: #fbf8f0;
+      --paper: #fbf8f0;
+      --surface: #fffdf7;
+      --surface-muted: #f4efe4;
+      --ink: #282d29;
+      --ink-muted: #625a4f;
+      --action: #59452b;
+      --on-action: #ffffff;
+      --clay: #a43b2c;
+      --border: #d5ccbb;
+      --control: #80715f;
+      --focus: #826341;
+      --error: #8b2f27;
+      --gutter: 1rem;
+      --content-max: 54rem;
+    }
+    * { box-sizing: border-box; }
+    body { margin: 0; background: #fbf8f0; }
+    button, textarea { font: inherit; }
+    button, a { -webkit-tap-highlight-color: transparent; }
+    a { color: #59452b; text-underline-offset: .16em; }
+    button:focus-visible, a:focus-visible, textarea:focus-visible {
+      outline: 3px solid #826341;
+      outline-offset: 3px;
+    }
+    .preview-tools {
+      display: flex;
+      flex-wrap: wrap;
+      align-items: center;
+      justify-content: space-between;
+      gap: .75rem 1rem;
+      max-width: 66rem;
+      margin: 1rem auto;
+      padding: 0 1rem;
+      color: #282d29;
+      font-size: .875rem;
+    }
+    .preview-tools strong { font-weight: 650; }
+    .preview-tools p { flex: 1 1 12rem; margin: 0; color: #625a4f; }
+    .preview-controls { display: flex; flex-wrap: wrap; gap: .4rem; }
+    .preview-controls button {
+      min-height: 44px;
+      padding: .45rem .65rem;
+      color: #282d29;
+      background: #fffdf7;
+      border: 1px solid #80715f;
+      border-radius: .125rem;
+      cursor: pointer;
+    }
+    .preview-controls button[aria-pressed="true"] {
+      color: #fff;
+      background: #59452b;
+      border-color: #59452b;
+    }
+    #app-frame {
+      max-width: 66rem;
+      min-height: 46rem;
+      margin: 0 auto 2rem;
+      background: #fbf8f0;
+      border: 1px solid #d5ccbb;
+    }
+    #app-frame[data-viewport="phone"] { max-width: 390px; }
+    .site-header {
+      display: flex;
+      flex-wrap: wrap;
+      align-items: center;
+      justify-content: space-between;
+      gap: .75rem 1rem;
+      padding: 1rem clamp(1rem, 3vw, 2rem);
+      border-bottom: 1px solid #d5ccbb;
+    }
+    .brand {
+      display: inline-flex;
+      align-items: center;
+      gap: .55rem;
+      color: #282d29;
+      text-decoration: none;
+    }
+    .brand-mark {
+      display: grid;
+      width: 2rem;
+      height: 2rem;
+      place-items: center;
+      color: #fff;
+      background: #59452b;
+      font-family: Georgia, "Times New Roman", serif;
+      font-size: 1.15rem;
+    }
+    .brand-name { font-family: Georgia, "Times New Roman", serif; font-size: 1.2rem; }
+    .main-nav { display: flex; flex-wrap: wrap; gap: .25rem .4rem; }
+    .main-nav a {
+      display: inline-flex;
+      min-height: 44px;
+      align-items: center;
+      padding: .4rem .65rem;
+      color: #625a4f;
+      text-decoration: none;
+      border-bottom: 2px solid transparent;
+    }
+    .main-nav a[aria-current="page"] {
+      color: #282d29;
+      border-bottom-color: #59452b;
+      font-weight: 650;
+    }
+    .page {
+      width: min(100%, 54rem);
+      margin: 0 auto;
+      padding: clamp(1rem, 3vw, 2rem);
+    }
+    .page-heading {
+      display: flex;
+      flex-wrap: wrap;
+      align-items: flex-start;
+      justify-content: space-between;
+      gap: 1rem;
+      padding-bottom: 1rem;
+      border-bottom: 1px solid #d5ccbb;
+    }
+    h1, h2, h3 { font-family: Georgia, "Times New Roman", serif; font-weight: 500; }
+    h1 { margin: 0; font-size: clamp(1.75rem, 5vw, 2.35rem); line-height: 1.2; }
+    .intro { max-width: 40rem; margin: .45rem 0 0; color: #625a4f; }
+    .runtime-status {
+      display: inline-flex;
+      min-height: 44px;
+      align-items: center;
+      gap: .5rem;
+      color: #282d29;
+      font-size: .875rem;
+    }
+    .status-mark { width: .65rem; height: .65rem; border: 1px solid #59452b; background: #59452b; }
+    [data-model="unavailable"] .status-mark { background: #fffdf7; border-color: #8b2f27; }
+    [data-model="unavailable"] .runtime-status { color: #8b2f27; }
+    .history-actions { display: flex; justify-content: flex-end; padding: .75rem 0; }
+    .text-button {
+      min-height: 44px;
+      padding: .4rem .55rem;
+      color: #59452b;
+      background: transparent;
+      border: 1px solid transparent;
+      text-decoration: underline;
+      text-underline-offset: .16em;
+      cursor: pointer;
+    }
+    .text-button:disabled { color: #625a4f; cursor: not-allowed; opacity: .7; }
+    .conversation {
+      min-height: 21rem;
+      padding: .75rem 0 1rem;
+    }
+    .date-divider {
+      margin: .25rem 0 1.25rem;
+      color: #625a4f;
+      font-size: .8125rem;
+      text-align: center;
+    }
+    .message { margin: 0 0 1.25rem; }
+    .message-label {
+      margin: 0 0 .35rem;
+      color: #625a4f;
+      font-size: .8125rem;
+      font-weight: 600;
+    }
+    .message.user { width: fit-content; max-width: min(88%, 38rem); margin-left: auto; }
+    .message.user .message-body {
+      padding: .75rem .9rem;
+      background: #f4efe4;
+      border: 1px solid #d5ccbb;
+    }
+    .message.assistant { max-width: 46rem; }
+    .message-body p { margin: 0 0 .6rem; }
+    .message-body p:last-child { margin-bottom: 0; }
+    .sources {
+      margin: .85rem 0 0;
+      padding: .65rem 0 0;
+      border-top: 1px solid #d5ccbb;
+      color: #625a4f;
+      font-size: .875rem;
+    }
+    .sources strong { display: block; margin-bottom: .35rem; color: #282d29; }
+    .source-row { padding: .35rem 0; }
+    .source-title { color: #282d29; font-weight: 600; }
+    .error-copy { color: #8b2f27; }
+    .empty-state {
+      max-width: 34rem;
+      margin: 3rem auto;
+      padding: 0 1rem;
+      text-align: center;
+    }
+    .empty-state h2 { margin: 0 0 .5rem; font-size: 1.65rem; }
+    .empty-state p { margin: 0; color: #625a4f; }
+    .status-note {
+      margin: .75rem 0 0;
+      padding: .7rem .8rem;
+      color: #8b2f27;
+      border-left: 3px solid #8b2f27;
+      background: #fffdf7;
+    }
+    .proposal {
+      margin-top: .9rem;
+      padding: .85rem 0;
+      border-top: 1px solid #d5ccbb;
+      border-bottom: 1px solid #d5ccbb;
+    }
+    .proposal h3 { margin: 0 0 .65rem; font-size: 1.2rem; }
+    .proposal dl {
+      display: grid;
+      grid-template-columns: minmax(6rem, 8rem) 1fr;
+      gap: .35rem .75rem;
+      margin: 0;
+    }
+    .proposal dt { color: #625a4f; }
+    .proposal dd { margin: 0; }
+    .proposal-actions { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: .9rem; }
+    .primary-button, .secondary-button {
+      min-height: 44px;
+      padding: .55rem .85rem;
+      border: 1px solid #59452b;
+      border-radius: .125rem;
+      cursor: pointer;
+    }
+    .primary-button { color: #fff; background: #59452b; }
+    .secondary-button { color: #59452b; background: #fffdf7; }
+    .composer {
+      padding-top: 1rem;
+      border-top: 1px solid #d5ccbb;
+    }
+    .composer label { display: block; margin-bottom: .35rem; font-weight: 600; }
+    .composer-row { display: flex; align-items: flex-end; gap: .65rem; }
+    .composer textarea {
+      display: block;
+      width: 100%;
+      min-height: 3.25rem;
+      max-height: 10rem;
+      resize: vertical;
+      padding: .65rem .75rem;
+      color: #282d29;
+      background: #fffdf7;
+      border: 1px solid #80715f;
+      border-radius: 0;
+    }
+    .composer-hint { margin: .4rem 0 0; color: #625a4f; font-size: .8125rem; }
+    .preview-foot { margin: .75rem 0 0; color: #625a4f; font-size: .75rem; }
+    dialog {
+      width: min(calc(100% - 2rem), 32rem);
+      padding: 1.25rem;
+      color: #282d29;
+      background: #fffdf7;
+      border: 1px solid #80715f;
+      border-radius: .125rem;
+    }
+    dialog::backdrop { background: rgba(40, 45, 41, .42); }
+    dialog h2 { margin: 0 0 .65rem; font-size: 1.5rem; }
+    dialog p { margin: 0; }
+    dialog .proposal-actions { justify-content: flex-end; }
+    @media (max-width: 600px) {
+      .preview-tools { align-items: flex-start; }
+      .preview-controls { width: 100%; }
+      .preview-controls button { flex: 1 1 auto; }
+      .site-header { align-items: flex-start; flex-direction: column; }
+      .main-nav { width: 100%; }
+      .main-nav a { padding-inline: .5rem; }
+      .page { padding: 1rem; }
+      .page-heading { flex-direction: column; }
+      .message.user { max-width: 94%; }
+      .composer-row { align-items: stretch; flex-direction: column; }
+      .composer-row .primary-button { align-self: flex-end; }
+      .proposal dl { grid-template-columns: minmax(5.5rem, 7rem) 1fr; }
+    }
+  </style>
+</head>
+<body>
+  <aside class="preview-tools" aria-label="Prototype controls">
+    <p><strong>Prototype controls</strong> ? Example conversation only; these controls are not part of the app.</p>
+    <div class="preview-controls" role="group" aria-label="Preview chatbot state">
+      <button type="button" data-preview="answer" aria-pressed="true">Answer</button>
+      <button type="button" data-preview="history" aria-pressed="false">Restored history</button>
+      <button type="button" data-preview="pending" aria-pressed="false">Pending</button>
+      <button type="button" data-preview="no-match" aria-pressed="false">No match</button>
+      <button type="button" data-preview="unavailable" aria-pressed="false">Model unavailable</button>
+      <button type="button" data-preview="story6" aria-pressed="false">Story 6 preview</button>
+      <button type="button" data-preview="story7" aria-pressed="false">Story 7 preview</button>
+      <button type="button" data-preview="clear" aria-pressed="false">Clear history</button>
+      <button type="button" id="viewport-toggle" aria-pressed="false">Phone view</button>
+    </div>
+  </aside>
+
+  <main id="app-frame" data-viewport="desktop" data-model="available">
+    <header class="site-header">
+      <a class="brand" href="#home" aria-label="Study Ledger home">
+        <span class="brand-mark" aria-hidden="true">S</span>
+        <span class="brand-name">Study Ledger</span>
+      </a>
+      <nav class="main-nav" aria-label="Main navigation">
+        <a href="#today">Today</a>
+        <a href="#inbox">Inbox</a>
+        <a href="#lists">Lists</a>
+        <a href="#chat" aria-current="page">Chat</a>
+      </nav>
+    </header>
+
+    <section class="page" aria-labelledby="page-title">
+      <div class="page-heading">
+        <div>
+          <h1 id="page-title">Chat</h1>
+          <p class="intro">Ask about saved tasks and reminders. This chat stays on this device.</p>
+        </div>
+        <div class="runtime-status" role="status" aria-live="polite">
+          <span class="status-mark" aria-hidden="true"></span>
+          <span id="runtime-label">Local model available</span>
+        </div>
+      </div>
+
+      <div class="history-actions">
+        <button type="button" id="clear-button" class="text-button">Clear history</button>
+      </div>
+
+      <section id="transcript" class="conversation" aria-label="Chat history" aria-live="polite" aria-relevant="additions text"></section>
+
+      <form id="composer" class="composer">
+        <label for="question">Your question</label>
+        <div class="composer-row">
+          <textarea id="question" name="message" rows="2" placeholder="Ask about your saved tasks or reminders?"></textarea>
+          <button type="submit" class="primary-button">Send</button>
+        </div>
+        <p class="composer-hint">Questions are processed by the local model. No cloud AI is used.</p>
+      </form>
+      <p class="preview-foot">Study Ledger direction ? Sample content illustrates layout and states; it is not saved app data.</p>
+    </section>
+  </main>
+
+  <dialog id="clear-dialog" aria-labelledby="clear-title" aria-describedby="clear-description">
+    <h2 id="clear-title">Clear chat history from this device?</h2>
+    <p id="clear-description">This also discards unconfirmed chat changes. Your saved notes, tasks, reminders, tags, and lists won?t be deleted.</p>
+    <div class="proposal-actions">
+      <button type="button" class="secondary-button" id="cancel-clear">Keep history</button>
+      <button type="button" class="primary-button" id="confirm-clear">Clear local history</button>
+    </div>
+  </dialog>
+
+  <script>
+    (function () {
+      const transcript = document.getElementById("transcript");
+      const frame = document.getElementById("app-frame");
+      const dialog = document.getElementById("clear-dialog");
+      const clearButton = document.getElementById("clear-button");
+      const runtimeLabel = document.getElementById("runtime-label");
+      const question = document.getElementById("question");
+      const previewButtons = Array.from(document.querySelectorAll("[data-preview]"));
+      let activeState = "answer";
+      let stateBeforeClear = "answer";
+
+      const answerMarkup = `
+        <p class="date-divider">Today</p>
+        <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+        <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>You have one task due tomorrow: review for the biology quiz at 4:00 PM.</p><div class="sources"><strong>From your saved items</strong><div class="source-row"><span class="source-title">Review biology quiz</span> ? Task ? Tomorrow, 4:00 PM</div></div></div></article>`;
+
+      const states = {
+        answer: { model: "available", markup: answerMarkup },
+        pending: { model: "available", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+          <article class="message assistant" role="status"><p class="message-label">Study Ledger</p><div class="message-body"><p>Checking your saved items locally?</p></div></article>` },
+        history: { model: "available", markup: `
+          <p class="date-divider">Earlier this week</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What reminders do I have this week?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>You have one reminder this week.</p><div class="sources"><strong>From your saved items</strong><div class="source-row"><span class="source-title">Lab check-in</span> ? Reminder ? Friday, 10:30 AM</div></div></div></article>
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>You have one task due tomorrow: review for the biology quiz at 4:00 PM.</p><div class="sources"><strong>From your saved items</strong><div class="source-row"><span class="source-title">Review biology quiz</span> ? Task ? Tomorrow, 4:00 PM</div></div></div></article>` },
+        "no-match": { model: "available", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I owe for tomorrow?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>I couldn?t find any saved tasks or reminders matching that. Try a different date or wording.</p></div></article>` },
+        unavailable: { model: "unavailable", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p class="error-copy">The local model is unavailable, so I couldn?t answer. Your question wasn?t sent to a cloud model. You can still use quick capture, Today/Upcoming, Inbox, and Lists.</p><div class="status-note">This question remains in your local chat history.</div></div></article>` },
+        story6: { model: "available", markup: `
+          <p class="date-divider">Today</p>
+              <article class="message user"><p class="message-label">You</p><div class="message-body"><p>Add a task to return my library book tomorrow at 4 PM.</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>Review this change before it is saved.</p><section class="proposal" aria-label="Proposed task">
+            <h3>Add task</h3><dl><dt>Task</dt><dd>Return library book</dd><dt>Due</dt><dd>Tomorrow, 4:00 PM (device-local time)</dd></dl>
+            <div class="proposal-actions"><button type="button" class="primary-button" data-action-confirm>Confirm</button><button type="button" class="secondary-button" data-action-cancel>Cancel</button></div>
+          </section></div></article>` },
+        story7: { model: "available", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>Apply the course tag BIO 101 to my lab report draft.</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>Review this change before it is saved.</p><section class="proposal" aria-label="Proposed tag change">
+            <h3>Apply course-specific tag</h3><dl><dt>Tag</dt><dd>BIO 101</dd><dt>Item</dt><dd>Lab report draft</dd><dt>Change</dt><dd>Add the tag; keep existing tags</dd></dl>
+            <div class="proposal-actions"><button type="button" class="primary-button" data-action-confirm>Confirm</button><button type="button" class="secondary-button" data-action-cancel>Cancel</button></div>
+          </section></div></article>` },
+        empty: { model: "available", markup: `
+          <div class="empty-state"><h2>Start with a question.</h2><p>Ask what?s coming up, or find a saved task or reminder. Your conversation stays on this device.</p></div>` }
+      };
+
+      function updateClearButton() {
+        clearButton.disabled = activeState === "empty";
+      }
+
+      function setState(name) {
+        activeState = name;
+        const state = states[name];
+        frame.dataset.model = state.model;
+        runtimeLabel.textContent = state.model === "available" ? "Local model available" : "Local model unavailable";
+        transcript.innerHTML = state.markup;
+        previewButtons.forEach(function (button) {
+          button.setAttribute("aria-pressed", String(button.dataset.preview === name));
+        });
+        updateClearButton();
+      }
+
+      function openClearDialog() {
+        stateBeforeClear = activeState;
+        previewButtons.forEach(function (button) {
+          button.setAttribute("aria-pressed", String(button.dataset.preview === "clear" || button.dataset.preview === activeState));
+        });
+        dialog.showModal();
+        document.getElementById("cancel-clear").focus();
+      }
+
+      previewButtons.forEach(function (button) {
+        button.addEventListener("click", function () {
+          if (button.dataset.preview === "clear") {
+            openClearDialog();
+            return;
+          }
+          setState(button.dataset.preview);
+        });
+      });
+
+      document.getElementById("viewport-toggle").addEventListener("click", function (event) {
+        const phone = frame.dataset.viewport !== "phone";
+        frame.dataset.viewport = phone ? "phone" : "desktop";
+        event.currentTarget.setAttribute("aria-pressed", String(phone));
+        event.currentTarget.textContent = phone ? "Desktop view" : "Phone view";
+      });
+
+      clearButton.addEventListener("click", function () {
+        openClearDialog();
+      });
+      document.getElementById("cancel-clear").addEventListener("click", function () {
+        dialog.close();
+        setState(stateBeforeClear);
+        clearButton.focus();
+      });
+      document.getElementById("confirm-clear").addEventListener("click", function () {
+        dialog.close();
+        setState("empty");
+        document.querySelector('[data-preview="clear"]').setAttribute("aria-pressed", "false");
+        clearButton.focus();
+      });
+      dialog.addEventListener("cancel", function (event) {
+        event.preventDefault();
+        dialog.close();
+        setState(stateBeforeClear);
+      });
+      dialog.addEventListener("keydown", function (event) {
+        if (event.key !== "Escape") return;
+        event.preventDefault();
+        dialog.close();
+        setState(stateBeforeClear);
+      });
+
+      transcript.addEventListener("click", function (event) {
+        if (event.target.matches("[data-action-confirm]")) {
+          const note = document.createElement("p");
+          note.className = "status-note";
+          note.textContent = "Confirmed in this prototype. The real app saves only after this explicit approval.";
+          event.target.closest(".message-body").appendChild(note);
+          event.target.closest(".proposal-actions").remove();
+        }
+        if (event.target.matches("[data-action-cancel]")) {
+          const note = document.createElement("p");
+          note.className = "status-note";
+          note.textContent = "Nothing was changed.";
+          event.target.closest(".message-body").appendChild(note);
+          event.target.closest(".proposal-actions").remove();
+        }
+      });
+
+      document.getElementById("composer").addEventListener("submit", function (event) {
+        event.preventDefault();
+        const text = question.value.trim();
+        if (!text) {
+          question.focus();
+          return;
+        }
+        setState("answer");
+        const user = document.createElement("article");
+        user.className = "message user";
+        user.innerHTML = '<p class="message-label">You</p><div class="message-body"></div>';
+        user.querySelector(".message-body").textContent = text;
+        const assistant = document.createElement("article");
+        assistant.className = "message assistant";
+        assistant.innerHTML = '<p class="message-label">Study Ledger</p><div class="message-body"><p>Prototype interaction only. In the app, this answer comes from matching saved records.</p></div>';
+        transcript.append(user, assistant);
+        question.value = "";
+      });
+
+      setState("answer");
+    })();
+  </script>
+</body>
+</html>
diff --git a/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/EXPERIENCE.md b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/EXPERIENCE.md
new file mode 100644
index 0000000..b7ae4d1
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/EXPERIENCE.md
@@ -0,0 +1,140 @@
+---
+title: "Local chatbot ? experience contract"
+status: final
+updated: "2026-12-09"
+sources:
+  - ../../../ux-epic-student-notes-and-todos/DESIGN.md
+  - ../../../ux-epic-student-notes-and-todos/EXPERIENCE.md
+  - ../../story-ask-and-retrieve-using-a-local-chatbot.md
+  - ../../story-create-and-safely-manage-tasks-and-reminders.md
+  - ../../story-organize-notes-tags-and-lists-in-chat.md
+  - ../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
+  - ../arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
+---
+
+# Local chatbot ? Experience
+
+## Foundation
+
+One separate, responsive Chat page in the existing single-student Django app. It uses a local model and stores one chronological conversation in local SQLite until the student clears it. Chat is read-only for Story 5; Stories 6 and 7 add only the confirmed writes in their tickets. Manual app flows stay available when inference is unavailable.
+
+The parent [DESIGN.md](../../../ux-epic-student-notes-and-todos/DESIGN.md) owns visual tokens and governs this page read-only. This contract owns chatbot behavior; the [epic UX router](./ux-epic-separate-chatbot.md) summarizes its scope. The chatbot stories, PRD, and architecture win on conflict.
+
+## Information Architecture
+
+| Surface | Reached from | Purpose |
+|---|---|---|
+| Chat | Main navigation ? Chat (`/chat/`) | Ask questions and resume the one local transcript |
+| Clear-history confirmation | Chat header action | Explain what clearing removes and preserve saved app items |
+| In-thread proposal | A valid Story 6 or 7 write request | Review one proposed change and explicitly confirm or cancel |
+| In-thread choices | An ambiguous target request | Select one numbered matching item before proposing a change |
+
+Today, Inbox, and Lists remain reachable from the existing navigation. Chat is not the only way to capture or organize app data.
+
+## Voice and Tone
+
+Use calm, factual language. State when the local model cannot answer, when no records match, and what will or will not be changed. Do not imply cloud processing, a successful save, or a complete answer without evidence.
+
+| Do | Don't |
+|---|---|
+| ?I couldn?t find any saved tasks or reminders matching that.? | ?You probably have?? |
+| ?The local model is unavailable. Your question wasn?t sent to a cloud model.? | ?We?ll try another AI.? |
+| ?Review this change before it is saved.? | ?Done? before confirmation and persistence. |
+| ?Your saved notes and tasks won?t be deleted.? | ?Clear everything? when only chat history is removed. |
+
+## Component Patterns
+
+| Component | Use | Behavioral rules |
+|---|---|---|
+| Chat destination | Existing main navigation | Open the separate Chat route. Keep Today, Inbox, and Lists available even when the model is down. |
+| Local-model status | Chat heading | Label the runtime as available or unavailable in text. Never indicate cloud fallback. |
+| Transcript | Chat page | Render one chronological local conversation, including failed turns. Returning later resumes this history. Do not present multiple named threads. |
+| Composer | Bottom of transcript | Label the question field; keep the student's submitted text visible while processing and after a failure. Prevent accidental duplicate submission while one request is pending. |
+| Grounded answer | Completed read-only query | Answer only from matching saved task/reminder records. Show a short ?From your saved items? list with actual titles, types, and relevant dates/times. |
+| No-match response | Completed query with zero matches | Explicitly report no match; never invent an item or imply the search failed. |
+| Failed turn | Missing runtime, timeout, invalid output | Preserve the question and show a controlled explanation. Exclude failed turns from subsequent model context as specified by architecture. Do not retry through a remote provider or perform a write. |
+| Clear history | Chat header | Open a confirmation before removing chat turns and pending proposals. Clearing does not delete or alter saved notes, tasks, reminders, tags, or lists. |
+| Numbered choices | Multiple matching targets in Story 6/7 | Show current candidates in a numbered list; accept only a displayed choice and do not propose a write until the target is unambiguous. |
+| Action preview | Story 6/7 write request | Show one exact deterministic proposal and explicit Confirm / Cancel controls. Confirm applies only that proposal; cancellation or invalidation performs no write. |
+
+## State Patterns
+
+| State | Surface | Treatment |
+|---|---|---|
+| First visit / empty history | Chat | Briefly explain local chat and present an empty transcript with a ready composer and example questions. |
+| Restored transcript | Chat | Load the same local transcript in chronological order, including failed turns. |
+| Inference pending | Chat | Keep the prompt visible, disable duplicate submission, and show ?Checking your saved items locally??; avoid a fake route-level skeleton. |
+| Answer | Chat | Display the record-grounded answer and actual matching source records. |
+| No match | Chat | State that no matching saved tasks/reminders were found; offer a plain prompt to adjust the wording or date. |
+| Model unavailable | Chat | Show an explicit local-runtime failure, retain the failed question, and keep quick capture, Today/Upcoming, Inbox, and Lists usable. No cloud fallback and no write. |
+| Invalid model output | Chat | Show an explicit unusable-response failure, retain the prompt, and do not fill missing fields or perform an action. |
+| Clear-history confirmation | Dialog on Chat | Explain that turns and pending proposals will be removed but saved app items remain. Cancel preserves history; confirm clears and returns to empty history. |
+| Cleared history | Chat | Show first-visit empty state. Ignore any late response tied to the deleted turn. |
+| Story 6/7 clarification | Transcript | Ask for missing information, or show numbered choices for ambiguous targets. No write while clarification is incomplete. |
+| Story 6/7 awaiting confirmation | Transcript | Show a deterministic summary and explicit Confirm / Cancel. A general ?yes? cannot approve another or stale proposal. |
+| Stale proposal | Transcript | Explain that the target changed and nothing was saved; ask the student to request a fresh proposal. |
+| Offline / permission | Chat | No browser permission is required and local inference requires no cloud connection. If the local runtime/app cannot respond, use the explicit unavailable state; the parent does not promise a fully offline app page. |
+| Focus | All controls | Visible focus follows reading order; answers, failures, and status changes are announced without moving focus unexpectedly. |
+
+## Interaction Primitives
+
+- Keep Chat as a separate destination; do not turn ordinary quick capture into an AI flow.
+- Story 5 questions retrieve from saved records. A no-match result is different from a runtime failure.
+- Preserve the transcript locally until explicit clearing. Clear only chat turns and unresolved chat proposals; never clear app data.
+- Keep model and history local. Do not send prompts or answers to cloud AI or remote logs; do not silently substitute another provider.
+- For Story 6/7, show one operation per proposal and bind Confirm/Cancel to the exact proposal. Ask for clarification when required fields or targets are uncertain.
+- Use the device-local timezone for reminder proposals. Show a 15-minute lead when a reminder lead is omitted; never guess a missing appointment time.
+- Completing one uniquely matched task after an explicit request is the only confirmation exception. Reminder cancellation and all other writes use their story-defined confirmation.
+
+## Accessibility Floor
+
+Every action and composer field has a programmatic label and keyboard operation. Focus remains visible and follows content order. Announce pending inference and completed answer/failure status in a polite live region; associate blocking errors with the affected turn. Confirmation must be operable by keyboard, and target choices must be readable as numbered options. No formal WCAG conformance claim or extra numeric contrast target is made; inherit the parent contract.
+
+## Responsive & Platform
+
+Use the existing responsive web navigation and a readable single-column transcript. At narrow widths, stack messages, proposal summaries, and actions without horizontal scrolling; keep the composer and all actions usable with touch and keyboard. Preserve the parent content measure and page gutters rather than adding a chatbot-specific grid.
+
+## Key Flows
+
+### Ask and retrieve (Story 5)
+
+1. The student opens Chat from the app navigation; the page restores the same local transcript or shows the empty state.
+2. They ask a question about saved tasks or reminders.
+3. The app shows local inference progress, then answers from matching records with a short source list?or reports no matching records.
+4. If the model is unavailable or its output is unusable, the failed prompt stays visible, no write occurs, and the student can move to Today, Inbox, or Lists.
+
+**Climax:** a useful answer names the saved records that support it.  
+**Recovery:** no-match and model failure remain distinct; neither fabricates information or silently calls a cloud provider.
+
+### Clear local chat history (Story 5)
+
+1. The student chooses ?Clear history.?
+2. A confirmation explains that the transcript and pending proposals will be removed, while saved app records remain.
+3. Cancel returns to the unchanged transcript; confirm returns to an empty Chat.
+
+**Climax:** chat is empty while notes, tasks, reminders, tags, and lists remain intact.  
+**Recovery:** a late inference response cannot recreate a cleared turn.
+
+### Create or manage a task/reminder (Story 6)
+
+1. The student describes one task/reminder action.
+2. The assistant asks for a missing reminder time, clarifies ambiguous fields, or presents numbered target choices as needed.
+3. The student reviews a summary with the title, optional task due time, reminder appointment, 15-minute default lead when applicable, and relevant changes.
+4. Confirm applies only that preview; Cancel leaves the saved data unchanged. A uniquely matched task completion requested explicitly may complete immediately.
+
+**Climax:** the student can see the exact effect before a write.  
+**Recovery:** incomplete, invalid, ambiguous, or stale proposals do not write; deletion requires explicit confirmation.
+
+### Organize notes, tags, and lists (Story 7)
+
+1. The student requests one note, tag, or list operation.
+2. The assistant finds or clarifies the target, showing numbered choices where needed.
+3. The assistant summarizes the exact note, predefined/course-specific tag, or list membership change.
+4. The student confirms or cancels; list membership remains at most one list per item.
+
+**Climax:** the student approves one clearly scoped organization change.  
+**Recovery:** invalid or ambiguous output does not write; list rename/delete and unsupported custom-tag categories are not offered.
+
+## Mockup
+
+[Interactive chatbot page prototype](./mockups/chatbot-page.html) shows a grounded answer, restored history, pending response, no-match, unavailable-model, Story 6 task proposal, Story 7 course-tag proposal, and clear-history confirmation. Its state and viewport switches are prototype controls, not app UI.
diff --git a/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/mockups/chatbot-page.html b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/mockups/chatbot-page.html
new file mode 100644
index 0000000..1656793
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/mockups/chatbot-page.html
@@ -0,0 +1,516 @@
+<!doctype html>
+<html lang="en">
+<head>
+  <meta charset="utf-8">
+  <meta name="viewport" content="width=device-width, initial-scale=1">
+  <meta name="description" content="Interactive Study Ledger local chatbot page prototype.">
+  <title>Chat ? Study Ledger prototype</title>
+  <style>
+    /* Governing contracts: parent DESIGN.md and the chatbot EXPERIENCE.md. */
+    :root {
+      color-scheme: light;
+      font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif;
+      color: #282d29;
+      background: #fbf8f0;
+      --paper: #fbf8f0;
+      --surface: #fffdf7;
+      --surface-muted: #f4efe4;
+      --ink: #282d29;
+      --ink-muted: #625a4f;
+      --action: #59452b;
+      --on-action: #ffffff;
+      --clay: #a43b2c;
+      --border: #d5ccbb;
+      --control: #80715f;
+      --focus: #826341;
+      --error: #8b2f27;
+      --gutter: 1rem;
+      --content-max: 54rem;
+    }
+    * { box-sizing: border-box; }
+    body { margin: 0; background: #fbf8f0; }
+    button, textarea { font: inherit; }
+    button, a { -webkit-tap-highlight-color: transparent; }
+    a { color: #59452b; text-underline-offset: .16em; }
+    button:focus-visible, a:focus-visible, textarea:focus-visible {
+      outline: 3px solid #826341;
+      outline-offset: 3px;
+    }
+    .preview-tools {
+      display: flex;
+      flex-wrap: wrap;
+      align-items: center;
+      justify-content: space-between;
+      gap: .75rem 1rem;
+      max-width: 66rem;
+      margin: 1rem auto;
+      padding: 0 1rem;
+      color: #282d29;
+      font-size: .875rem;
+    }
+    .preview-tools strong { font-weight: 650; }
+    .preview-tools p { flex: 1 1 12rem; margin: 0; color: #625a4f; }
+    .preview-controls { display: flex; flex-wrap: wrap; gap: .4rem; }
+    .preview-controls button {
+      min-height: 44px;
+      padding: .45rem .65rem;
+      color: #282d29;
+      background: #fffdf7;
+      border: 1px solid #80715f;
+      border-radius: .125rem;
+      cursor: pointer;
+    }
+    .preview-controls button[aria-pressed="true"] {
+      color: #fff;
+      background: #59452b;
+      border-color: #59452b;
+    }
+    #app-frame {
+      max-width: 66rem;
+      min-height: 46rem;
+      margin: 0 auto 2rem;
+      background: #fbf8f0;
+      border: 1px solid #d5ccbb;
+    }
+    #app-frame[data-viewport="phone"] { max-width: 390px; }
+    .site-header {
+      display: flex;
+      flex-wrap: wrap;
+      align-items: center;
+      justify-content: space-between;
+      gap: .75rem 1rem;
+      padding: 1rem clamp(1rem, 3vw, 2rem);
+      border-bottom: 1px solid #d5ccbb;
+    }
+    .brand {
+      display: inline-flex;
+      align-items: center;
+      gap: .55rem;
+      color: #282d29;
+      text-decoration: none;
+    }
+    .brand-mark {
+      display: grid;
+      width: 2rem;
+      height: 2rem;
+      place-items: center;
+      color: #fff;
+      background: #59452b;
+      font-family: Georgia, "Times New Roman", serif;
+      font-size: 1.15rem;
+    }
+    .brand-name { font-family: Georgia, "Times New Roman", serif; font-size: 1.2rem; }
+    .main-nav { display: flex; flex-wrap: wrap; gap: .25rem .4rem; }
+    .main-nav a {
+      display: inline-flex;
+      min-height: 44px;
+      align-items: center;
+      padding: .4rem .65rem;
+      color: #625a4f;
+      text-decoration: none;
+      border-bottom: 2px solid transparent;
+    }
+    .main-nav a[aria-current="page"] {
+      color: #282d29;
+      border-bottom-color: #59452b;
+      font-weight: 650;
+    }
+    .page {
+      width: min(100%, 54rem);
+      margin: 0 auto;
+      padding: clamp(1rem, 3vw, 2rem);
+    }
+    .page-heading {
+      display: flex;
+      flex-wrap: wrap;
+      align-items: flex-start;
+      justify-content: space-between;
+      gap: 1rem;
+      padding-bottom: 1rem;
+      border-bottom: 1px solid #d5ccbb;
+    }
+    h1, h2, h3 { font-family: Georgia, "Times New Roman", serif; font-weight: 500; }
+    h1 { margin: 0; font-size: clamp(1.75rem, 5vw, 2.35rem); line-height: 1.2; }
+    .intro { max-width: 40rem; margin: .45rem 0 0; color: #625a4f; }
+    .runtime-status {
+      display: inline-flex;
+      min-height: 44px;
+      align-items: center;
+      gap: .5rem;
+      color: #282d29;
+      font-size: .875rem;
+    }
+    .status-mark { width: .65rem; height: .65rem; border: 1px solid #59452b; background: #59452b; }
+    [data-model="unavailable"] .status-mark { background: #fffdf7; border-color: #8b2f27; }
+    [data-model="unavailable"] .runtime-status { color: #8b2f27; }
+    .history-actions { display: flex; justify-content: flex-end; padding: .75rem 0; }
+    .text-button {
+      min-height: 44px;
+      padding: .4rem .55rem;
+      color: #59452b;
+      background: transparent;
+      border: 1px solid transparent;
+      text-decoration: underline;
+      text-underline-offset: .16em;
+      cursor: pointer;
+    }
+    .text-button:disabled { color: #625a4f; cursor: not-allowed; opacity: .7; }
+    .conversation {
+      min-height: 21rem;
+      padding: .75rem 0 1rem;
+    }
+    .date-divider {
+      margin: .25rem 0 1.25rem;
+      color: #625a4f;
+      font-size: .8125rem;
+      text-align: center;
+    }
+    .message { margin: 0 0 1.25rem; }
+    .message-label {
+      margin: 0 0 .35rem;
+      color: #625a4f;
+      font-size: .8125rem;
+      font-weight: 600;
+    }
+    .message.user { width: fit-content; max-width: min(88%, 38rem); margin-left: auto; }
+    .message.user .message-body {
+      padding: .75rem .9rem;
+      background: #f4efe4;
+      border: 1px solid #d5ccbb;
+    }
+    .message.assistant { max-width: 46rem; }
+    .message-body p { margin: 0 0 .6rem; }
+    .message-body p:last-child { margin-bottom: 0; }
+    .sources {
+      margin: .85rem 0 0;
+      padding: .65rem 0 0;
+      border-top: 1px solid #d5ccbb;
+      color: #625a4f;
+      font-size: .875rem;
+    }
+    .sources strong { display: block; margin-bottom: .35rem; color: #282d29; }
+    .source-row { padding: .35rem 0; }
+    .source-title { color: #282d29; font-weight: 600; }
+    .error-copy { color: #8b2f27; }
+    .empty-state {
+      max-width: 34rem;
+      margin: 3rem auto;
+      padding: 0 1rem;
+      text-align: center;
+    }
+    .empty-state h2 { margin: 0 0 .5rem; font-size: 1.65rem; }
+    .empty-state p { margin: 0; color: #625a4f; }
+    .status-note {
+      margin: .75rem 0 0;
+      padding: .7rem .8rem;
+      color: #8b2f27;
+      border-left: 3px solid #8b2f27;
+      background: #fffdf7;
+    }
+    .proposal {
+      margin-top: .9rem;
+      padding: .85rem 0;
+      border-top: 1px solid #d5ccbb;
+      border-bottom: 1px solid #d5ccbb;
+    }
+    .proposal h3 { margin: 0 0 .65rem; font-size: 1.2rem; }
+    .proposal dl {
+      display: grid;
+      grid-template-columns: minmax(6rem, 8rem) 1fr;
+      gap: .35rem .75rem;
+      margin: 0;
+    }
+    .proposal dt { color: #625a4f; }
+    .proposal dd { margin: 0; }
+    .proposal-actions { display: flex; flex-wrap: wrap; gap: .5rem; margin-top: .9rem; }
+    .primary-button, .secondary-button {
+      min-height: 44px;
+      padding: .55rem .85rem;
+      border: 1px solid #59452b;
+      border-radius: .125rem;
+      cursor: pointer;
+    }
+    .primary-button { color: #fff; background: #59452b; }
+    .secondary-button { color: #59452b; background: #fffdf7; }
+    .composer {
+      padding-top: 1rem;
+      border-top: 1px solid #d5ccbb;
+    }
+    .composer label { display: block; margin-bottom: .35rem; font-weight: 600; }
+    .composer-row { display: flex; align-items: flex-end; gap: .65rem; }
+    .composer textarea {
+      display: block;
+      width: 100%;
+      min-height: 3.25rem;
+      max-height: 10rem;
+      resize: vertical;
+      padding: .65rem .75rem;
+      color: #282d29;
+      background: #fffdf7;
+      border: 1px solid #80715f;
+      border-radius: 0;
+    }
+    .composer-hint { margin: .4rem 0 0; color: #625a4f; font-size: .8125rem; }
+    .preview-foot { margin: .75rem 0 0; color: #625a4f; font-size: .75rem; }
+    dialog {
+      width: min(calc(100% - 2rem), 32rem);
+      padding: 1.25rem;
+      color: #282d29;
+      background: #fffdf7;
+      border: 1px solid #80715f;
+      border-radius: .125rem;
+    }
+    dialog::backdrop { background: rgba(40, 45, 41, .42); }
+    dialog h2 { margin: 0 0 .65rem; font-size: 1.5rem; }
+    dialog p { margin: 0; }
+    dialog .proposal-actions { justify-content: flex-end; }
+    @media (max-width: 600px) {
+      .preview-tools { align-items: flex-start; }
+      .preview-controls { width: 100%; }
+      .preview-controls button { flex: 1 1 auto; }
+      .site-header { align-items: flex-start; flex-direction: column; }
+      .main-nav { width: 100%; }
+      .main-nav a { padding-inline: .5rem; }
+      .page { padding: 1rem; }
+      .page-heading { flex-direction: column; }
+      .message.user { max-width: 94%; }
+      .composer-row { align-items: stretch; flex-direction: column; }
+      .composer-row .primary-button { align-self: flex-end; }
+      .proposal dl { grid-template-columns: minmax(5.5rem, 7rem) 1fr; }
+    }
+  </style>
+</head>
+<body>
+  <aside class="preview-tools" aria-label="Prototype controls">
+    <p><strong>Prototype controls</strong> ? Example conversation only; these controls are not part of the app.</p>
+    <div class="preview-controls" role="group" aria-label="Preview chatbot state">
+      <button type="button" data-preview="answer" aria-pressed="true">Answer</button>
+      <button type="button" data-preview="history" aria-pressed="false">Restored history</button>
+      <button type="button" data-preview="pending" aria-pressed="false">Pending</button>
+      <button type="button" data-preview="no-match" aria-pressed="false">No match</button>
+      <button type="button" data-preview="unavailable" aria-pressed="false">Model unavailable</button>
+      <button type="button" data-preview="story6" aria-pressed="false">Story 6 preview</button>
+      <button type="button" data-preview="story7" aria-pressed="false">Story 7 preview</button>
+      <button type="button" data-preview="clear" aria-pressed="false">Clear history</button>
+      <button type="button" id="viewport-toggle" aria-pressed="false">Phone view</button>
+    </div>
+  </aside>
+
+  <main id="app-frame" data-viewport="desktop" data-model="available">
+    <header class="site-header">
+      <a class="brand" href="#home" aria-label="Study Ledger home">
+        <span class="brand-mark" aria-hidden="true">S</span>
+        <span class="brand-name">Study Ledger</span>
+      </a>
+      <nav class="main-nav" aria-label="Main navigation">
+        <a href="#today">Today</a>
+        <a href="#inbox">Inbox</a>
+        <a href="#lists">Lists</a>
+        <a href="#chat" aria-current="page">Chat</a>
+      </nav>
+    </header>
+
+    <section class="page" aria-labelledby="page-title">
+      <div class="page-heading">
+        <div>
+          <h1 id="page-title">Chat</h1>
+          <p class="intro">Ask about saved tasks and reminders. This chat stays on this device.</p>
+        </div>
+        <div class="runtime-status" role="status" aria-live="polite">
+          <span class="status-mark" aria-hidden="true"></span>
+          <span id="runtime-label">Local model available</span>
+        </div>
+      </div>
+
+      <div class="history-actions">
+        <button type="button" id="clear-button" class="text-button">Clear history</button>
+      </div>
+
+      <section id="transcript" class="conversation" aria-label="Chat history" aria-live="polite" aria-relevant="additions text"></section>
+
+      <form id="composer" class="composer">
+        <label for="question">Your question</label>
+        <div class="composer-row">
+          <textarea id="question" name="message" rows="2" placeholder="Ask about your saved tasks or reminders?"></textarea>
+          <button type="submit" class="primary-button">Send</button>
+        </div>
+        <p class="composer-hint">Questions are processed by the local model. No cloud AI is used.</p>
+      </form>
+      <p class="preview-foot">Study Ledger direction ? Sample content illustrates layout and states; it is not saved app data.</p>
+    </section>
+  </main>
+
+  <dialog id="clear-dialog" aria-labelledby="clear-title" aria-describedby="clear-description">
+    <h2 id="clear-title">Clear chat history from this device?</h2>
+    <p id="clear-description">This also discards unconfirmed chat changes. Your saved notes, tasks, reminders, tags, and lists won?t be deleted.</p>
+    <div class="proposal-actions">
+      <button type="button" class="secondary-button" id="cancel-clear">Keep history</button>
+      <button type="button" class="primary-button" id="confirm-clear">Clear local history</button>
+    </div>
+  </dialog>
+
+  <script>
+    (function () {
+      const transcript = document.getElementById("transcript");
+      const frame = document.getElementById("app-frame");
+      const dialog = document.getElementById("clear-dialog");
+      const clearButton = document.getElementById("clear-button");
+      const runtimeLabel = document.getElementById("runtime-label");
+      const question = document.getElementById("question");
+      const previewButtons = Array.from(document.querySelectorAll("[data-preview]"));
+      let activeState = "answer";
+      let stateBeforeClear = "answer";
+
+      const answerMarkup = `
+        <p class="date-divider">Today</p>
+        <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+        <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>You have one task due tomorrow: review for the biology quiz at 4:00 PM.</p><div class="sources"><strong>From your saved items</strong><div class="source-row"><span class="source-title">Review biology quiz</span> ? Task ? Tomorrow, 4:00 PM</div></div></div></article>`;
+
+      const states = {
+        answer: { model: "available", markup: answerMarkup },
+        pending: { model: "available", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+          <article class="message assistant" role="status"><p class="message-label">Study Ledger</p><div class="message-body"><p>Checking your saved items locally?</p></div></article>` },
+        history: { model: "available", markup: `
+          <p class="date-divider">Earlier this week</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What reminders do I have this week?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>You have one reminder this week.</p><div class="sources"><strong>From your saved items</strong><div class="source-row"><span class="source-title">Lab check-in</span> ? Reminder ? Friday, 10:30 AM</div></div></div></article>
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>You have one task due tomorrow: review for the biology quiz at 4:00 PM.</p><div class="sources"><strong>From your saved items</strong><div class="source-row"><span class="source-title">Review biology quiz</span> ? Task ? Tomorrow, 4:00 PM</div></div></div></article>` },
+        "no-match": { model: "available", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I owe for tomorrow?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>I couldn?t find any saved tasks or reminders matching that. Try a different date or wording.</p></div></article>` },
+        unavailable: { model: "unavailable", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>What do I have due tomorrow?</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p class="error-copy">The local model is unavailable, so I couldn?t answer. Your question wasn?t sent to a cloud model. You can still use quick capture, Today/Upcoming, Inbox, and Lists.</p><div class="status-note">This question remains in your local chat history.</div></div></article>` },
+        story6: { model: "available", markup: `
+          <p class="date-divider">Today</p>
+              <article class="message user"><p class="message-label">You</p><div class="message-body"><p>Add a task to return my library book tomorrow at 4 PM.</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>Review this change before it is saved.</p><section class="proposal" aria-label="Proposed task">
+            <h3>Add task</h3><dl><dt>Task</dt><dd>Return library book</dd><dt>Due</dt><dd>Tomorrow, 4:00 PM (device-local time)</dd></dl>
+            <div class="proposal-actions"><button type="button" class="primary-button" data-action-confirm>Confirm</button><button type="button" class="secondary-button" data-action-cancel>Cancel</button></div>
+          </section></div></article>` },
+        story7: { model: "available", markup: `
+          <p class="date-divider">Today</p>
+          <article class="message user"><p class="message-label">You</p><div class="message-body"><p>Apply the course tag BIO 101 to my lab report draft.</p></div></article>
+          <article class="message assistant"><p class="message-label">Study Ledger</p><div class="message-body"><p>Review this change before it is saved.</p><section class="proposal" aria-label="Proposed tag change">
+            <h3>Apply course-specific tag</h3><dl><dt>Tag</dt><dd>BIO 101</dd><dt>Item</dt><dd>Lab report draft</dd><dt>Change</dt><dd>Add the tag; keep existing tags</dd></dl>
+            <div class="proposal-actions"><button type="button" class="primary-button" data-action-confirm>Confirm</button><button type="button" class="secondary-button" data-action-cancel>Cancel</button></div>
+          </section></div></article>` },
+        empty: { model: "available", markup: `
+          <div class="empty-state"><h2>Start with a question.</h2><p>Ask what?s coming up, or find a saved task or reminder. Your conversation stays on this device.</p></div>` }
+      };
+
+      function updateClearButton() {
+        clearButton.disabled = activeState === "empty";
+      }
+
+      function setState(name) {
+        activeState = name;
+        const state = states[name];
+        frame.dataset.model = state.model;
+        runtimeLabel.textContent = state.model === "available" ? "Local model available" : "Local model unavailable";
+        transcript.innerHTML = state.markup;
+        previewButtons.forEach(function (button) {
+          button.setAttribute("aria-pressed", String(button.dataset.preview === name));
+        });
+        updateClearButton();
+      }
+
+      function openClearDialog() {
+        stateBeforeClear = activeState;
+        previewButtons.forEach(function (button) {
+          button.setAttribute("aria-pressed", String(button.dataset.preview === "clear" || button.dataset.preview === activeState));
+        });
+        dialog.showModal();
+        document.getElementById("cancel-clear").focus();
+      }
+
+      previewButtons.forEach(function (button) {
+        button.addEventListener("click", function () {
+          if (button.dataset.preview === "clear") {
+            openClearDialog();
+            return;
+          }
+          setState(button.dataset.preview);
+        });
+      });
+
+      document.getElementById("viewport-toggle").addEventListener("click", function (event) {
+        const phone = frame.dataset.viewport !== "phone";
+        frame.dataset.viewport = phone ? "phone" : "desktop";
+        event.currentTarget.setAttribute("aria-pressed", String(phone));
+        event.currentTarget.textContent = phone ? "Desktop view" : "Phone view";
+      });
+
+      clearButton.addEventListener("click", function () {
+        openClearDialog();
+      });
+      document.getElementById("cancel-clear").addEventListener("click", function () {
+        dialog.close();
+        setState(stateBeforeClear);
+        clearButton.focus();
+      });
+      document.getElementById("confirm-clear").addEventListener("click", function () {
+        dialog.close();
+        setState("empty");
+        document.querySelector('[data-preview="clear"]').setAttribute("aria-pressed", "false");
+        clearButton.focus();
+      });
+      dialog.addEventListener("cancel", function (event) {
+        event.preventDefault();
+        dialog.close();
+        setState(stateBeforeClear);
+      });
+      dialog.addEventListener("keydown", function (event) {
+        if (event.key !== "Escape") return;
+        event.preventDefault();
+        dialog.close();
+        setState(stateBeforeClear);
+      });
+
+      transcript.addEventListener("click", function (event) {
+        if (event.target.matches("[data-action-confirm]")) {
+          const note = document.createElement("p");
+          note.className = "status-note";
+          note.textContent = "Confirmed in this prototype. The real app saves only after this explicit approval.";
+          event.target.closest(".message-body").appendChild(note);
+          event.target.closest(".proposal-actions").remove();
+        }
+        if (event.target.matches("[data-action-cancel]")) {
+          const note = document.createElement("p");
+          note.className = "status-note";
+          note.textContent = "Nothing was changed.";
+          event.target.closest(".message-body").appendChild(note);
+          event.target.closest(".proposal-actions").remove();
+        }
+      });
+
+      document.getElementById("composer").addEventListener("submit", function (event) {
+        event.preventDefault();
+        const text = question.value.trim();
+        if (!text) {
+          question.focus();
+          return;
+        }
+        setState("answer");
+        const user = document.createElement("article");
+        user.className = "message user";
+        user.innerHTML = '<p class="message-label">You</p><div class="message-body"></div>';
+        user.querySelector(".message-body").textContent = text;
+        const assistant = document.createElement("article");
+        assistant.className = "message assistant";
+        assistant.innerHTML = '<p class="message-label">Study Ledger</p><div class="message-body"><p>Prototype interaction only. In the app, this answer comes from matching saved records.</p></div>';
+        transcript.append(user, assistant);
+        question.value = "";
+      });
+
+      setState("answer");
+    })();
+  </script>
+</body>
+</html>
diff --git a/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/ux-epic-separate-chatbot.md b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/ux-epic-separate-chatbot.md
new file mode 100644
index 0000000..2e04d56
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/ux-epic-separate-chatbot/ux-epic-separate-chatbot.md
@@ -0,0 +1,78 @@
+---
+title: "Local chatbot ? epic UX design"
+template: ux-epic
+status: final
+created: "2026-12-09"
+updated: "2026-12-09"
+sources:
+  - ../../../ux-epic-student-notes-and-todos/DESIGN.md
+  - ../../../ux-epic-student-notes-and-todos/EXPERIENCE.md
+  - ../../story-ask-and-retrieve-using-a-local-chatbot.md
+  - ../../story-create-and-safely-manage-tasks-and-reminders.md
+  - ../../story-organize-notes-tags-and-lists-in-chat.md
+  - ../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md
+  - ../arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md
+companions:
+  - EXPERIENCE.md
+---
+
+# Local chatbot ? epic UX design
+
+## Table of Contents
+
+- [Context and inherited system](#context-and-inherited-system)
+- [Screens and IA](#screens-and-ia)
+- [Flows and journeys](#flows-and-journeys)
+- [States and edge cases](#states-and-edge-cases)
+- [Component and visual deltas](#component-and-visual-deltas)
+- [Microcopy and accessibility](#microcopy-and-accessibility)
+- [Mockups and visual references](#mockups-and-visual-references)
+- [System impact and deferred](#system-impact-and-deferred)
+- [Open questions](#open-questions)
+
+## Context and inherited system
+
+This design adds one separate, responsive Chat page to the existing student app. It inherits the parent [Study Ledger design system](../../../ux-epic-student-notes-and-todos/DESIGN.md) and its behavioral [experience contract](../../../ux-epic-student-notes-and-todos/EXPERIENCE.md); no child `DESIGN.md` or new visual tokens are introduced. The warm paper canvas, serif headings, practical sans-serif controls, dark ink actions, restrained clay accent, and quiet separators remain unchanged.
+
+The [local chatbot PRD](../prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md) and [chatbot architecture](../arch-epic-local-ai-chatbot/arch-epic-local-ai-chatbot.md) govern local inference, the single transcript retained until cleared, retrieval from saved records, and fail-closed writes. **Story 5** owns chat, history, clearing, grounded answers, no-match, model availability, and the 4?8 GB RAM feasibility gate. **Stories 6 and 7** extend the same page with confirmed task/reminder and note/tag/list actions only after that gate; this UX does not relax their confirmation rules.
+
+The companion [EXPERIENCE.md](./EXPERIENCE.md) is the implementation-facing contract. The prototype is illustrative; the stories, PRD, architecture, and parent design system win on conflict.
+
+## Screens and IA
+
+| Story | Design scope | Requirements |
+|---|---|---|
+| Story 5 | Separate page, local history, clear-history state, grounded retrieval and failure states | E02-FR-01, E02-FR-08 |
+| Story 6 | Task/reminder proposals and safe target selection | E02-FR-02?05 |
+| Story 7 | Note/tag/list proposals and safe target selection | E02-FR-06?07 |
+
+Routes and surfaces are specified in [EXPERIENCE.md#information-architecture](./EXPERIENCE.md#information-architecture). Keep quick capture, Today/Upcoming, Inbox, and Lists reachable when inference is unavailable.
+
+## Flows and journeys
+
+The ask/retrieve, clear-history, task/reminder, and organization journeys?including their climax and recovery beats?are specified in [EXPERIENCE.md#key-flows](./EXPERIENCE.md#key-flows).
+
+## States and edge cases
+
+Empty, restored, pending, answer, no-match, failure, clear, confirmation, stale-target, focus, and offline/permission behavior is defined in [EXPERIENCE.md#state-patterns](./EXPERIENCE.md#state-patterns).
+
+## Component and visual deltas
+
+The page inherits parent Study Ledger tokens read-only; it introduces no child `DESIGN.md` or new global component. Chat-specific behavior and visual deltas are in [EXPERIENCE.md#component-patterns](./EXPERIENCE.md#component-patterns).
+
+## Microcopy and accessibility
+
+Recommended wording and accessibility behavior are in [EXPERIENCE.md#voice-and-tone](./EXPERIENCE.md#voice-and-tone) and [EXPERIENCE.md#accessibility-floor](./EXPERIENCE.md#accessibility-floor).
+
+## Mockups and visual references
+
+- [Interactive chatbot page prototype](./mockups/chatbot-page.html) ? Study Ledger page layout with switchable restored-history, pending, grounded-answer, no-match, model-unavailable, Story 6 task-preview, Story 7 tag-preview, and clear-history states. Desktop/phone preview controls are tooling, not product UI.
+- Parent [DESIGN.md](../../../ux-epic-student-notes-and-todos/DESIGN.md) ? visual tokens and brand rules inherited read-only.
+
+## System impact and deferred
+
+No global token, component-library, or parent design-system change is needed. Add Chat as a local destination in the existing navigation, and keep inference/history controls within that page. Story 5's representative-device feasibility result remains a product gate before Stories 6 and 7; provisional latency or parsing aspirations are not presented as user-facing guarantees.
+
+## Open questions
+
+- **Clear-history confirmation:** The prototype uses an explicit confirmation before destructive clearing. `[ASSUMPTION: this extra confirmation is preferred even though the story requires a clear-history action but does not mandate a confirmation step.]` Owner: product; revisit before implementation if one-step clearing is preferred.
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot.md b/_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot.md
new file mode 100644
index 0000000..d89a2e4
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-ask-and-retrieve-using-a-local-chatbot.md
@@ -0,0 +1,64 @@
+---
+id: 5
+type: story
+title: "Ask and retrieve using a local chatbot"
+parent: epic-student-notes-todos
+covers: [R8]
+after: [4]
+refined: true
+hitl: true
+risk: high
+---
+
+# Ask and retrieve using a local chatbot
+
+## Description
+
+Students can open a separate local chatbot, ask database-grounded questions about saved tasks and reminders, resume or clear local chat history, and continue using the ordinary app when local inference is unavailable. A representative 4?8 GB RAM device validates parsing and ordinary-response medians before Stories 6 and 7 proceed.
+
+## Requirements
+
+1. **Open local chat and preserve history** (R8 / E02-FR-01)
+   **Given** the student opens the separate chatbot page
+   **When** they send a request or return later
+   **Then** the app uses a local model and chat history is retained locally
+   **And** the student can clear that history and local-only processing is not replaced by a cloud provider
+
+2. **Answer from saved tasks and reminders** (R8 / E02-FR-08)
+   **Given** tasks and reminders are saved in the app
+   **When** the student asks a question about saved tasks or reminders
+   **Then** the answer is grounded in matching database records
+   **And** no matching information is reported instead of inventing a result
+
+3. **Stay usable when local inference fails** (R8 / E02-FR-01)
+   **Given** the local model is unavailable or returns unusable output
+   **When** the student uses the chatbot
+   **Then** the app shows an explicit failure and performs no write
+   **And** the ordinary quick-capture, inbox, Today/Upcoming, and organization flows remain usable
+
+4. **Pass the representative-device feasibility gate** (R8 / E02-FR-01, E02-FR-08)
+   **Given** a representative device with 4?8 GB of RAM and 100 varied English prompts
+   **When** parsing accuracy and ordinary prompt-to-answer time are measured
+   **Then** the run reports exact parsing results and the median ordinary response time
+   **And** the initial at-least-98% parsing and under-five-second median aspirations are confirmed or revised before Stories 6 and 7 proceed
+
+## Boundaries
+
+- Must not change: this story does not create, edit, delete, complete, or schedule items through chat.
+- Must not change: the model and chat history remain local; no chat content is sent to a cloud AI provider.
+- Story 6 owns task/reminder writes and Story 7 owns note/tag/list writes.
+
+## Notes
+
+- Hitl: A person supplies and validates the representative 4?8 GB RAM test device and reviews the benchmark report.
+- Assumption: Preliminary smoke tests on the current development laptop do not satisfy the representative-device feasibility gate.
+- Assumption: The under-five-second target is measured as the median ordinary prompt-to-complete-answer time.
+- Risk rationale: high because a missed feasibility gate would block the remaining local-chatbot stories or require a model or product trade-off.
+
+## References
+
+- parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
+- parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
+- prd ? _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-01 and R8
+- chatbot-prd ? _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-01 and E02-FR-08; Chunky story slice map; Instrumentation
+- architecture ? _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Django and SQLite design; AD-7
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-correct-notes-and-tasks-plan.md b/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-correct-notes-and-tasks-plan.md
index 5671861..8b585b2 100644
--- a/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-correct-notes-and-tasks-plan.md
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-correct-notes-and-tasks-plan.md
@@ -33,6 +33,13 @@ context:
 
 </frozen-after-approval>
 
+## UX Review Criteria Addendum
+
+Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved capture behavior.
+
+- Review the Today/Inbox capture form and Edit type control against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md). The suggested type remains visible before submission; it updates only while untouched, a manual choice persists as text changes, clearing resets to Note, and one Add saves the selected type.
+- Keep tags and list assignment out of quick capture. At 390px and 1440px viewport widths, the selected type, Add action, validation errors, and focus state remain clear without horizontal scrolling.
+
 ## Code Map
 
 - `organizer/services/classification.py` -- deterministic, local AD-4 classifier: reminder cues precede task cues and otherwise return Note.
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-receive-an-appointment-reminder-plan.md b/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-receive-an-appointment-reminder-plan.md
index c14ca00..ccce80d 100644
--- a/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-receive-an-appointment-reminder-plan.md
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-capture-and-receive-an-appointment-reminder-plan.md
@@ -43,6 +43,13 @@ context:
 
 </frozen-after-approval>
 
+## UX Review Criteria Addendum
+
+Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved delivery or reminder behavior.
+
+- Review Today/Inbox capture, Edit reminder timing, and Notification settings against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md) and [EXPERIENCE.md](../ux-epic-student-notes-and-todos/EXPERIENCE.md). Keep the type suggestion visible before Add and retain the reminder timing and permission states.
+- At 390px and 1440px viewport widths, preserve readable labels, visible focus, and existing empty/error/unavailable messaging without horizontal scrolling.
+
 ## Code Map
 
 - `manage.py`, `config/`, `requirements.txt` -- new Django/SQLite runtime; no app or package manifest exists.
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-create-and-safely-manage-tasks-and-reminders.md b/_bmad-output/epic-student-notes-todos/tickets/story-create-and-safely-manage-tasks-and-reminders.md
new file mode 100644
index 0000000..7565897
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-create-and-safely-manage-tasks-and-reminders.md
@@ -0,0 +1,66 @@
+---
+id: 6
+type: story
+title: "Create and safely manage tasks and reminders"
+parent: epic-student-notes-todos
+covers: [R8]
+after: [5]
+refined: true
+hitl: false
+risk: high
+---
+
+# Create and safely manage tasks and reminders
+
+## Description
+
+After the local chatbot foundation passes feasibility, students can create, edit, complete, cancel, or delete tasks and reminders through natural language with clarification, confirmation, and ambiguity handling.
+
+## Requirements
+
+1. **Create a task with safe confirmation** (R8 / E02-FR-02)
+   **Given** the chatbot is available and the student describes a task
+   **When** the chatbot proposes a title and optional due date/time
+   **Then** it preserves an omitted date as undated and does not save until the student confirms the summary
+
+2. **Create a reminder with appointment and lead** (R8 / E02-FR-03)
+   **Given** the student describes a reminder
+   **When** no specific appointment time or lead is stated
+   **Then** the chatbot asks for the specific time and uses a 15-minute lead for confirmation
+   **And** the reminder saves only after confirmation in the student's device-local timezone
+
+3. **Clarify and edit existing items** (R8 / E02-FR-04)
+   **Given** the student asks to edit a task or reminder
+   **When** no item or several items match
+   **Then** the chatbot asks for clarification or presents numbered choices
+   **And** no edit saves until the student confirms a summary of the proposed changes
+
+4. **Complete, cancel, or delete safely** (R8 / E02-FR-05)
+   **Given** the student asks to complete, cancel, or delete an item
+   **When** exactly one task is completed by an explicit student request
+   **Then** that task may complete immediately
+   **And** ambiguous targets require selection, reminder cancellation requires confirmation while retaining the reminder item, and deletion requires explicit confirmation
+
+5. **Prevent unauthorized mutations** (R8 / E02-FR-02 through E02-FR-05)
+   **Given** a chatbot response is incomplete, invalid, or unusable
+   **When** the app receives it
+   **Then** no write is inferred or performed
+   **And** verification records zero unauthorized task/reminder creations, edits, completions, cancellations, or deletions
+
+## Boundaries
+
+- Must not change: quick-capture and manual item flows remain available and unchanged.
+- Must not change: one student, local Django/SQLite storage, and existing reminder appointment/lead rules apply.
+- Story 7 owns note, tag, and list writes.
+
+## Notes
+
+- Risk rationale: high because confirmation, ambiguity, and deletion rules prevent unintended mutations.
+
+## References
+
+- parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
+- parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
+- prd ? _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-03, E01-FR-04, and E01-FR-05
+- chatbot-prd ? _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-02 through E02-FR-05; Chunky story slice map; Rules
+- architecture ? _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Capture and reminder flows; AD-1?AD-5
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists-plan.md b/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists-plan.md
index 586b659..14f9c77 100644
--- a/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists-plan.md
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists-plan.md
@@ -45,6 +45,13 @@ context:
 
 </frozen-after-approval>
 
+## UX Review Criteria Addendum
+
+Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved organization behavior.
+
+- Review Inbox tag filters, Edit organization controls, Lists, and item metadata against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md) and [EXPERIENCE.md](../ux-epic-student-notes-and-todos/EXPERIENCE.md). Keep tags and list membership secondary to capture and item content; Lists remains in main navigation, tags/list assignment stays in Edit, and tag filters use OR matching.
+- At 390px and 1440px viewport widths, keep tag choices, list selection, saved membership, and filter results readable and keyboard-operable without horizontal scrolling. Retain the single-list limit and explicit save-error recovery.
+
 ## Code Map
 
 - `organizer/models.py` ? add Tag, OrganizerList, Entry tags many-to-many, and nullable Entry.organizer_list.
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists.md b/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists.md
index bdf02bc..be92426 100644
--- a/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists.md
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-organize-items-with-tags-and-lists.md
@@ -23,7 +23,7 @@ risk: medium
 
 ## Description
 
-Students can apply predefined tags to notes, tasks, and reminders, then filter the inbox by one or more tags. They can create mixed-type lists and assign each item to at most one list.
+Students can apply predefined tags to notes, tasks, and reminders, then filter the inbox by one or more tags. The local AI chatbot may additionally create and apply course-specific tags. Students can create mixed-type lists and assign each item to at most one list.
 
 ## Requirements
 
@@ -64,7 +64,7 @@ Students can apply predefined tags to notes, tasks, and reminders, then filter t
 
 ## Boundaries
 
-- Must not change: tags use only the fixed PRD catalog; users cannot create or edit catalog tags.
+- Must not change: the predefined tag catalog remains fixed and uneditable; only the AI chatbot may create course-specific tags, and other custom tags remain unsupported.
 - Must not change: tag or list changes do not alter an item's type, due date, or reminder schedule.
 
 ## Notes
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-organize-notes-tags-and-lists-in-chat.md b/_bmad-output/epic-student-notes-todos/tickets/story-organize-notes-tags-and-lists-in-chat.md
new file mode 100644
index 0000000..68b62aa
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-organize-notes-tags-and-lists-in-chat.md
@@ -0,0 +1,61 @@
+---
+id: 7
+type: story
+title: "Organize notes, tags, and lists in chat"
+parent: epic-student-notes-todos
+covers: [R8]
+after: [5, 6]
+refined: true
+hitl: false
+risk: medium
+---
+
+# Organize notes, tags, and lists in chat
+
+## Description
+
+Students can create and search notes, apply predefined or course-specific tags, create lists, and assign or remove items from lists through the local chatbot with confirmation before writes.
+
+## Requirements
+
+1. **Create and search notes** (R8 / E02-FR-07)
+   **Given** the student asks the chatbot to create or find a note
+   **When** the chatbot identifies a valid note action
+   **Then** creation waits for an explicit summary confirmation and search returns matching saved notes
+   **And** no note write occurs for an ambiguous or incomplete request
+
+2. **Apply allowed tags** (R8 / E02-FR-06)
+   **Given** the student asks to apply a tag to a note, task, or reminder
+   **When** the target is identified
+   **Then** the student chooses from or approves a predefined tag or an explicitly course-specific tag
+   **And** the chatbot confirms the change before saving and does not create another custom-tag category
+
+3. **Manage lists safely** (R8 / E02-FR-07)
+   **Given** the student asks to create a list or change item membership
+   **When** multiple target items match or a list write is proposed
+   **Then** the chatbot asks for clarification or shows numbered choices and summarizes the write
+   **And** the change saves only after confirmation and keeps each item in no more than one list
+
+4. **Prevent unauthorized organization writes** (R8 / E02-FR-06, E02-FR-07)
+   **Given** a chatbot organization response is incomplete or invalid
+   **When** the app receives it
+   **Then** no note, tag, list, or membership change is inferred or performed
+   **And** verification records zero unauthorized organization mutations
+
+## Boundaries
+
+- Must not change: list renaming and list deletion are out of scope.
+- Must not change: predefined tags remain fixed and only course-specific tags may be created by the chatbot.
+- Must not change: existing mixed-item and at-most-one-list membership rules apply.
+
+## Notes
+
+- Risk rationale: medium because incorrect tag or list mutations make saved items harder to find.
+
+## References
+
+- parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md
+- parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements
+- prd ? _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-06, E01-FR-07, and E01-FR-08
+- chatbot-prd ? _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-06 and E02-FR-07; Chunky story slice map
+- architecture ? _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Organization; Persistence model; AD-7?AD-8
diff --git a/_bmad-output/epic-student-notes-todos/tickets/story-review-and-complete-actionable-items-plan.md b/_bmad-output/epic-student-notes-todos/tickets/story-review-and-complete-actionable-items-plan.md
index 6f4a64e..42d4ef2 100644
--- a/_bmad-output/epic-student-notes-todos/tickets/story-review-and-complete-actionable-items-plan.md
+++ b/_bmad-output/epic-student-notes-todos/tickets/story-review-and-complete-actionable-items-plan.md
@@ -45,6 +45,13 @@ context:
 
 </frozen-after-approval>
 
+## UX Review Criteria Addendum
+
+Added 2026-12-09 after selection of the Study Ledger direction. This applies to follow-up visual styling only and does not change the story's approved task grouping or completion behavior.
+
+- Review Today/Upcoming and task rows against the epic [DESIGN.md](../ux-epic-student-notes-and-todos/DESIGN.md) and [EXPERIENCE.md](../ux-epic-student-notes-and-todos/EXPERIENCE.md). Keep task type, due timing, completion, and reminder state distinguishable with quiet separators and readable hierarchy.
+- At 390px and 1440px viewport widths, preserve the Today/Upcoming order, keyboard focus, and empty/error states without horizontal scrolling; do not make notes appear actionable or alter completion behavior.
+
 ## Code Map
 
 - `organizer/models.py` -- reuse `Entry.due_at` and `Entry.completed_at`; no new persistence model is needed.
diff --git a/_bmad-output/epic-student-notes-todos/tickets/tickets.toml b/_bmad-output/epic-student-notes-todos/tickets/tickets.toml
index d1fe58d..91cf040 100644
--- a/_bmad-output/epic-student-notes-todos/tickets/tickets.toml
+++ b/_bmad-output/epic-student-notes-todos/tickets/tickets.toml
@@ -79,3 +79,57 @@ references = [
   "wireframe ? _bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/wireframes/lofi-flow-board.html",
 ]
 refine = true
+
+[[entry]]
+id = 5
+type = "story"
+title = "Ask and retrieve using a local chatbot"
+description = "Students can open a separate local chatbot, ask database-grounded questions about saved tasks and reminders, resume or clear local chat history, and continue using the ordinary app when local inference is unavailable. A representative 4?8 GB RAM device validates parsing and ordinary-response medians before Stories 6 and 7 proceed."
+verify = "Ask task/reminder questions against saved records and verify grounded answers or a no-match result; verify chat history, clearing, local-only inference, unavailable-model fallback, and the feasibility benchmark on a representative 4?8 GB RAM device."
+covers = ["R8"]
+after = [4]
+hitl = true
+risk = "high"
+references = [
+  "parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements",
+  "prd ? _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-01 and R8",
+  "chatbot-prd ? _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-01 and E02-FR-08; Chunky story slice map; Instrumentation",
+  "architecture ? _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Django and SQLite design; AD-7",
+]
+refine = true
+
+[[entry]]
+id = 6
+type = "story"
+title = "Create and safely manage tasks and reminders"
+description = "After the local chatbot foundation passes feasibility, students can create, edit, complete, cancel, or delete tasks and reminders through natural language with clarification, confirmation, and ambiguity handling."
+verify = "Create and edit tasks/reminders, complete a uniquely matching task, cancel or delete only as confirmed, verify ambiguous targets require selection, and confirm zero unauthorized writes."
+covers = ["R8"]
+after = [5]
+hitl = false
+risk = "high"
+references = [
+  "parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements",
+  "prd ? _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-03, E01-FR-04, and E01-FR-05",
+  "chatbot-prd ? _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-02 through E02-FR-05; Chunky story slice map; Rules",
+  "architecture ? _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Capture and reminder flows; AD-1?AD-5",
+]
+refine = true
+
+[[entry]]
+id = 7
+type = "story"
+title = "Organize notes, tags, and lists in chat"
+description = "Students can create and search notes, apply predefined or course-specific tags, create lists, and assign or remove items from lists through the local chatbot with confirmation before writes."
+verify = "Create/search notes, apply allowed tags, create lists, assign/remove items, and verify every write is confirmed and only supported course-specific tags or predefined tags are created."
+covers = ["R8"]
+after = [5, 6]
+hitl = false
+risk = "medium"
+references = [
+  "parent ? _bmad-output/epic-student-notes-todos/epic-student-notes-todos.md, Requirements",
+  "prd ? _bmad-output/epic-student-notes-todos/prd-epic-student-notes-todos/prd-epic-student-notes-todos.md, E01-FR-06, E01-FR-07, and E01-FR-08",
+  "chatbot-prd ? _bmad-output/epic-student-notes-todos/tickets/epic-local-ai-chatbot/prd-epic-local-ai-chatbot/prd-epic-local-ai-chatbot.md, E02-FR-06 and E02-FR-07; Chunky story slice map",
+  "architecture ? _bmad-output/epic-student-notes-todos/arch-epic-student-notes-todos/arch-epic-student-notes-todos.md, Organization; Persistence model; AD-7?AD-8",
+]
+refine = true
diff --git a/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/.working/direction-comparison.html b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/.working/direction-comparison.html
new file mode 100644
index 0000000..c4a9afd
--- /dev/null
+++ b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/.working/direction-comparison.html
@@ -0,0 +1,295 @@
+<!doctype html>
+<html lang="en">
+<head>
+  <meta charset="utf-8">
+  <meta name="viewport" content="width=device-width, initial-scale=1">
+  <title>Visual direction study ? student notes and todos</title>
+  <style>
+    :root {
+      color-scheme: light;
+      font: 15px/1.5 system-ui, sans-serif;
+      color: #20252b;
+      background: #e9ebed;
+    }
+    * { box-sizing: border-box; }
+    body { margin: 0; }
+    button, input, select { font: inherit; }
+    button { cursor: pointer; }
+    .toolbar {
+      position: sticky;
+      top: 0;
+      z-index: 2;
+      display: flex;
+      justify-content: space-between;
+      align-items: center;
+      flex-wrap: wrap;
+      gap: .75rem;
+      padding: .8rem 1rem;
+      background: #20252b;
+      color: #fff;
+    }
+    .toolbar p { margin: 0; font-size: .9rem; }
+    .toolbar strong { display: block; }
+    .controls { display: flex; flex-wrap: wrap; gap: .5rem; }
+    .controls button {
+      min-height: 44px;
+      padding: .45rem .8rem;
+      border: 1px solid #aeb5bc;
+      border-radius: 4px;
+      background: #fff;
+      color: #20252b;
+    }
+    .controls button[aria-pressed="true"] { background: #f0c879; border-color: #f0c879; }
+    .board {
+      display: grid;
+      grid-template-columns: repeat(3, minmax(0, 1fr));
+      align-items: start;
+      gap: 1rem;
+      max-width: 1440px;
+      margin: 0 auto;
+      padding: 1rem;
+    }
+    .direction { min-width: 0; }
+    .direction-label {
+      min-height: 5.2rem;
+      padding: .2rem .25rem .75rem;
+      color: #343a40;
+    }
+    .direction-label h2 { margin: 0; font-size: 1.15rem; }
+    .direction-label p { margin: .25rem 0 0; font-size: .88rem; }
+    .screen { min-height: 650px; overflow: hidden; }
+    .screen header { display: flex; justify-content: space-between; align-items: center; gap: .75rem; }
+    .brand { font-weight: 750; }
+    nav { display: flex; flex-wrap: wrap; gap: .65rem; }
+    nav a { color: inherit; text-decoration: none; }
+    main { padding: 1rem; }
+    h1 { margin: .25rem 0 .25rem; }
+    h3 { margin: 1.25rem 0 .5rem; }
+    p { margin: .35rem 0; }
+    .eyebrow { font-size: .72rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }
+    .muted { opacity: .73; }
+    .capture { margin: 1rem 0 1.35rem; padding: 1rem; }
+    .capture label { display: block; margin-bottom: .35rem; font-size: .88rem; font-weight: 650; }
+    .capture input, .capture select {
+      width: 100%;
+      min-height: 44px;
+      margin-bottom: .65rem;
+      padding: .6rem .7rem;
+    }
+    .capture button { min-height: 44px; padding: .55rem .9rem; }
+    .item { padding: .8rem 0; }
+    .item p { margin: .2rem 0; }
+    .chips { display: flex; flex-wrap: wrap; gap: .35rem; margin-top: .55rem; }
+    .chip { display: inline-block; padding: .13rem .5rem; font-size: .77rem; }
+    .meta { font-size: .82rem; }
+    .empty-note { display: none; margin-top: .8rem; }
+    .empty .items { display: none; }
+    .empty .empty-note { display: block; }
+    .mobile-preview .board { grid-template-columns: minmax(0, 390px); justify-content: center; }
+    .mobile-preview .screen { min-height: 0; }
+    .mobile-preview .direction-label { min-height: 0; }
+
+    .ledger .screen {
+      background: #fbf8f0;
+      color: #282d29;
+      border: 1px solid #d5ccbb;
+      box-shadow: 0 8px 22px #59452b18;
+      font-family: Georgia, "Times New Roman", serif;
+    }
+    .ledger .screen header {
+      display: block;
+      padding: 1rem 1.15rem .8rem;
+      border-bottom: 1px solid #d5ccbb;
+    }
+    .ledger .brand { font-size: 1.2rem; }
+    .ledger nav { margin-top: .65rem; font-family: system-ui, sans-serif; font-size: .84rem; }
+    .ledger h1 { font-size: 1.85rem; font-weight: 500; }
+    .ledger h3 { font-weight: 500; }
+    .ledger .eyebrow { color: #826341; font-family: system-ui, sans-serif; }
+    .ledger .capture { border-top: 1px solid #b9a98e; border-bottom: 1px solid #b9a98e; }
+    .ledger .capture input, .ledger .capture select {
+      border: 0;
+      border-bottom: 1px solid #9c8b73;
+      border-radius: 0;
+      background: transparent;
+    }
+    .ledger .capture button { border: 0; background: #59452b; color: white; }
+    .ledger .item { border-top: 1px solid #d5ccbb; }
+    .ledger .chip { border: 1px solid #c8bca7; border-radius: 2px; color: #59452b; }
+    .ledger .empty-note { padding-left: .8rem; border-left: 2px solid #a43b2c; }
+
+    .utility .screen {
+      background: #f4f7fb;
+      color: #192b3d;
+      border: 1px solid #cbd6e2;
+      font-family: system-ui, sans-serif;
+    }
+    .utility .screen header { padding: .8rem 1rem; background: #173a5e; color: white; }
+    .utility .brand { font-size: .96rem; }
+    .utility nav { font-size: .78rem; }
+    .utility nav a:first-child { padding-bottom: .15rem; border-bottom: 2px solid #efb94d; }
+    .utility main { padding: .85rem 1rem; }
+    .utility h1 { font-size: 1.55rem; }
+    .utility h3 { font-size: 1rem; }
+    .utility .capture { border: 1px solid #cbd6e2; border-radius: 8px; background: white; }
+    .utility .capture input, .utility .capture select { border: 1px solid #9bacc0; border-radius: 5px; background: #fff; }
+    .utility .capture button { border: 0; border-radius: 5px; background: #1769aa; color: white; }
+    .utility .item { display: grid; grid-template-columns: 1fr auto; gap: .2rem .5rem; border-top: 1px solid #cbd6e2; }
+    .utility .item > p { grid-column: 1 / -1; }
+    .utility .chip { border-radius: 999px; background: #e2edf7; color: #194f7c; }
+    .utility .empty-note { padding: .75rem; border-left: 3px solid #1769aa; background: #e5eef7; }
+
+    .catalog .screen {
+      background: #f1eee5;
+      color: #263a33;
+      border: 1px solid #aeb8a9;
+      font-family: "Courier New", monospace;
+    }
+    .catalog .screen header { padding: .85rem 1rem; background: #29473d; color: #f8f4e8; }
+    .catalog .brand { font-size: .91rem; letter-spacing: .06em; text-transform: uppercase; }
+    .catalog nav { gap: .4rem; font-size: .75rem; }
+    .catalog nav a { padding: .25rem .35rem; border: 1px solid #9cae9c; }
+    .catalog main { padding: 1rem; }
+    .catalog h1 { font-family: Georgia, "Times New Roman", serif; font-size: 1.75rem; font-weight: 500; }
+    .catalog h3 { font-size: .9rem; }
+    .catalog .eyebrow { color: #944536; }
+    .catalog .capture { border: 1px solid #b9b19e; background: #fbf8ef; box-shadow: 3px 3px 0 #d0c9b8; }
+    .catalog .capture input, .catalog .capture select { border: 1px solid #8e9b88; border-radius: 0; background: #fffdf7; }
+    .catalog .capture button { border: 0; background: #944536; color: #fff; }
+    .catalog .item { margin: .55rem 0; padding: .75rem; border: 1px solid #c4bdad; background: #fbf8ef; box-shadow: 2px 2px 0 #d0c9b8; }
+    .catalog .chip { background: #e0e6db; color: #29473d; }
+    .catalog .chip:last-child { background: #f0dfd6; color: #753b30; }
+    .catalog .empty-note { padding: .7rem; border: 1px dashed #944536; background: #fbf8ef; }
+
+    @media (max-width: 900px) {
+      .board { grid-template-columns: repeat(2, minmax(0, 1fr)); }
+    }
+    @media (max-width: 620px) {
+      .board { grid-template-columns: minmax(0, 1fr); padding: .75rem; }
+      .direction-label { min-height: 0; padding-top: .5rem; }
+      .screen { min-height: 0; }
+      .toolbar { position: static; }
+    }
+  </style>
+</head>
+<body>
+  <header class="toolbar">
+    <div>
+      <strong>Visual direction study</strong>
+      <p>Same student workflow, three distinct visual personalities. Concept only; existing interactions stay fixed.</p>
+    </div>
+    <div class="controls" role="group" aria-label="Preview controls">
+      <button type="button" data-view="desktop" aria-pressed="true">Desktop view</button>
+      <button type="button" data-view="mobile" aria-pressed="false">Mobile view</button>
+      <button type="button" data-state="populated" aria-pressed="true">Populated</button>
+      <button type="button" data-state="empty" aria-pressed="false">Empty</button>
+    </div>
+  </header>
+  <div class="board">
+    <article class="direction ledger">
+      <div class="direction-label">
+        <h2>1. Study Ledger</h2>
+        <p>Warm paper, quiet serif headings, generous reading rhythm, and restrained ink accents.</p>
+      </div>
+      <section class="screen" aria-label="Study Ledger direction">
+        <header><div class="brand">Notes &amp; reminders</div><nav aria-label="Main navigation"><a href="#">Today</a><a href="#">Inbox</a><a href="#">Lists</a></nav></header>
+        <main>
+          <p class="eyebrow">Wednesday ? December 9</p>
+          <h1>Today and upcoming</h1>
+          <p class="muted">A clear place for what you need to remember.</p>
+          <section class="capture">
+            <label for="ledger-body">Quick capture</label>
+            <input id="ledger-body" value="Submit the lab report">
+            <label for="ledger-kind">Suggested type</label>
+            <select id="ledger-kind"><option selected>Task</option><option>Note</option><option>Reminder</option></select>
+            <button type="button">Add to inbox</button>
+          </section>
+          <h3>Today</h3>
+          <div class="items">
+            <article class="item"><p><strong>Submit the lab report</strong></p><p class="meta muted">Task ? Due today ? Study group</p><div class="chips"><span class="chip">deadline</span><span class="chip">urgent</span></div></article>
+            <article class="item"><p><strong>Meet academic advisor</strong></p><p class="meta muted">Reminder ? Tomorrow, 10:30</p><div class="chips"><span class="chip">advisor</span></div></article>
+          </div>
+          <p class="empty-note">Nothing needs attention today. Your captured items remain in the Inbox.</p>
+        </main>
+      </section>
+    </article>
+    <article class="direction utility">
+      <div class="direction-label">
+        <h2>2. Clear Study Desk</h2>
+        <p>Direct hierarchy, cool neutral surfaces, compact scanning, and a confident campus-blue action.</p>
+      </div>
+      <section class="screen" aria-label="Clear Study Desk direction">
+        <header><div class="brand">Notes &amp; reminders</div><nav aria-label="Main navigation"><a href="#">Today</a><a href="#">Inbox</a><a href="#">Lists</a></nav></header>
+        <main>
+          <p class="eyebrow">Wednesday, December 9</p>
+          <h1>Today</h1>
+          <p class="muted">Your next actions, without the extra sorting.</p>
+          <section class="capture">
+            <label for="utility-body">Quick capture</label>
+            <input id="utility-body" value="Submit the lab report">
+            <label for="utility-kind">Suggested type</label>
+            <select id="utility-kind"><option selected>Task</option><option>Note</option><option>Reminder</option></select>
+            <button type="button">Add to inbox</button>
+          </section>
+          <h3>Needs attention</h3>
+          <div class="items">
+            <article class="item"><p><strong>Submit the lab report</strong></p><p class="meta muted">Task ? Due today</p><div class="chips"><span class="chip">deadline</span><span class="chip">urgent</span><span class="chip">Study group</span></div></article>
+            <article class="item"><p><strong>Meet academic advisor</strong></p><p class="meta muted">Reminder ? Tomorrow, 10:30</p><div class="chips"><span class="chip">advisor</span></div></article>
+          </div>
+          <p class="empty-note">Nothing needs attention today. Your captured items remain in the Inbox.</p>
+        </main>
+      </section>
+    </article>
+    <article class="direction catalog">
+      <div class="direction-label">
+        <h2>3. Library Cards</h2>
+        <p>Catalog-inspired item cards, forest-and-clay accents, and visible labels for quick re-finding.</p>
+      </div>
+      <section class="screen" aria-label="Library Cards direction">
+        <header><div class="brand">Notes &amp; reminders</div><nav aria-label="Main navigation"><a href="#">Today</a><a href="#">Inbox</a><a href="#">Lists</a></nav></header>
+        <main>
+          <p class="eyebrow">Your study index ? Wednesday, Dec 9</p>
+          <h1>Today and upcoming</h1>
+          <p class="muted">Capture now. Organize when you have a moment.</p>
+          <section class="capture">
+            <label for="catalog-body">Quick capture</label>
+            <input id="catalog-body" value="Submit the lab report">
+            <label for="catalog-kind">Suggested type</label>
+            <select id="catalog-kind"><option selected>Task</option><option>Note</option><option>Reminder</option></select>
+            <button type="button">Add to inbox</button>
+          </section>
+          <h3>Today ? 1 item</h3>
+          <div class="items">
+            <article class="item"><p class="eyebrow">Task ? Due today</p><p><strong>Submit the lab report</strong></p><div class="chips"><span class="chip">deadline</span><span class="chip">urgent</span></div><p class="meta muted">List: Study group</p></article>
+            <article class="item"><p class="eyebrow">Reminder ? Tomorrow, 10:30</p><p><strong>Meet academic advisor</strong></p><div class="chips"><span class="chip">advisor</span></div></article>
+          </div>
+          <p class="empty-note">Nothing needs attention today. Your captured items remain in the Inbox.</p>
+        </main>
+      </section>
+    </article>
+  </div>
+  <script>
+    (function () {
+      const body = document.body;
+      document.querySelectorAll("[data-view]").forEach(function (button) {
+        button.addEventListener("click", function () {
+          body.classList.toggle("mobile-preview", button.dataset.view === "mobile");
+          document.querySelectorAll("[data-view]").forEach(function (item) {
+            item.setAttribute("aria-pressed", String(item === button));
+          });
+        });
+      });
+      document.querySelectorAll("[data-state]").forEach(function (button) {
+        button.addEventListener("click", function () {
+          document.querySelectorAll(".screen").forEach(function (screen) {
+            screen.classList.toggle("empty", button.dataset.state === "empty");
+          });
+          document.querySelectorAll("[data-state]").forEach(function (item) {
+            item.setAttribute("aria-pressed", String(item === button));
+          });
+        });
+      });
+    })();
+  </script>
+</body>
+</html>
diff --git a/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
index a1257e2..d3f3ef4 100644
--- a/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
+++ b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/DESIGN.md
@@ -1,97 +1,117 @@
 ---
-name: Student notes and todos
-description: Provisional reference for the current epic UI; values are observed in the shipped stylesheet, not a user-approved visual direction.
+name: Study Ledger
+description: Epic-level visual direction for a calm, paper-and-ink student notes and todos app.
 status: final
-updated: "2026-12-04"
+updated: "2026-12-09"
 sources:
-  - ../../../organizer/static/organizer/app.css
+  - ./EXPERIENCE.md
+  - ./ux-epic-student-notes-and-todos.md
+  - ../tickets/story-organize-items-with-tags-and-lists.md
 colors:
-  background: '#f4f6f8'
-  text-primary: '#17212b'
-  navigation: '#16324f'
-  on-navigation: '#ffffff'
-  action: '#1769aa'
+  background: '#fbf8f0'
+  surface: '#fffdf7'
+  surface-muted: '#f4efe4'
+  text-primary: '#282d29'
+  text-secondary: '#625a4f'
+  action: '#59452b'
   on-action: '#ffffff'
-  surface: '#ffffff'
-  border: '#d5dde5'
-  control-border: '#8797a8'
-  text-secondary: '#526273'
-  item-type: '#24577d'
-  error: '#a32121'
-  status-success: '#e4f4e9'
+  accent-clay: '#a43b2c'
+  border: '#d5ccbb'
+  control-border: '#80715f'
+  focus: '#826341'
+  error: '#8b2f27'
 typography:
   body:
-    fontFamily: system-ui, sans-serif
+    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif'
     fontSize: 1rem
     fontWeight: '400'
+    lineHeight: '1.5'
   heading:
-    fontFamily: system-ui, sans-serif
-    fontWeight: '700'
+    fontFamily: 'Georgia, "Times New Roman", serif'
+    fontWeight: '500'
+    lineHeight: '1.2'
+  label:
+    fontFamily: 'system-ui, -apple-system, "Segoe UI", sans-serif'
+    fontSize: 0.875rem
+    fontWeight: '600'
 rounded:
-  sm: 0.3rem
-  md: 0.6rem
+  sm: 0
+  md: 0.125rem
 spacing:
-  base: 1rem
+  unit: 0.5rem
+  gutter: 1rem
+  section: 1.5rem
+  content-max: 54rem
 components:
   quick-capture:
-    background: '{colors.surface}'
-    border: '1px solid {colors.border}'
-    radius: '{rounded.md}'
-    padding: '{spacing.base}'
+    background: '{colors.background}'
+    borderBlock: '1px solid {colors.border}'
+    padding: '{spacing.gutter}'
+  capture-control:
+    background: transparent
+    border: '0'
+    borderBottom: '1px solid {colors.control-border}'
+    radius: '{rounded.sm}'
   primary-button:
     background: '{colors.action}'
     foreground: '{colors.on-action}'
-    radius: '{rounded.sm}'
-    padding: '0.55rem 0.85rem'
+    radius: '{rounded.md}'
   item-row:
-    background: '{colors.surface}'
+    background: transparent
+    borderTop: '1px solid {colors.border}'
+    padding: '{spacing.gutter}'
+  tag-chip:
+    background: '{colors.surface-muted}'
+    foreground: '{colors.text-primary}'
     border: '1px solid {colors.border}'
     radius: '{rounded.md}'
-    padding: '{spacing.base}'
   type-label:
-    color: '{colors.item-type}'
-  form-control:
-    border: '1px solid {colors.control-border}'
-    radius: '{rounded.sm}'
+    color: '{colors.focus}'
 ---
 
 ## Brand & Style
 
-This is an observed baseline extracted from the current [app stylesheet](../../../organizer/static/organizer/app.css), not a newly selected brand system. The first design exploration remains lo-fi; replace or confirm these values after the user chooses a visual direction.
+Study Ledger should feel like a well-kept study notebook: warm paper, clear ink, and calm order. Use serif headings for a quiet editorial note, with practical sans-serif body text, labels, and controls. Keep the product useful before it feels decorative: quick capture leads, organization stays easy to scan, and the interface avoids productivity hype.
 
 ## Colors
 
-- `background` and `surface` distinguish the page canvas from content blocks.
-- `navigation` and `action` are the current dark-blue header and primary button colors; their text uses white.
-- `text-primary`, `text-secondary`, `item-type`, `border`, `control-border`, `error`, and `status-success` are observed text, label, and state colors.
+- `background` is the warm paper canvas; `surface` distinguishes form controls and raised content without a bright-white glare.
+- `text-primary` and `text-secondary` carry reading hierarchy. Keep essential copy in the primary ink color.
+- `action` is the restrained dark-brown primary action color; `on-action` labels it clearly.
+- `accent-clay` is a sparing secondary accent for emphasis, never the only signal for a state.
+- `border` and `control-border` separate content and define usable controls. `focus` and `error` remain distinct, readable states.
 
 ## Typography
 
-The current UI uses the platform `system-ui` stack. Preserve readable browser-native sizing unless a later visual direction deliberately changes it.
+Use the Georgia serif stack for page and section headings only. System sans-serif carries item text, helper copy, labels, buttons, and form controls. Keep body text at a readable 1rem baseline and let it wrap naturally; avoid all-caps body text and decorative display sizes.
 
 ## Layout & Spacing
 
-The current layout centers a 54rem content column and uses 1rem page padding, with a single-column mobile layout below 600px. This is an observed implementation baseline, not an approved layout constraint.
+Keep the current readable content measure near `{spacing.content-max}` with `{spacing.gutter}` page gutters. Quick capture remains the first prominent surface on Today and Inbox. Separate item rows with quiet rules rather than nested cards. At narrow widths, stack navigation and item actions, preserve the route hierarchy, and prevent horizontal scrolling; the exact breakpoint may be tuned during implementation.
 
 ## Shapes
 
-The current CSS uses 0.3rem control/button corners and 0.6rem content-block corners.
+Use square edges or only `{rounded.md}` rounding. Prefer thin rules and open space over shadows, pill tags, or a stack of elevated cards. Tag chips may have a subtle rectangular outline but should remain secondary to item text.
 
 ## Components
 
-| Component | Current visual treatment |
+| Component | Visual treatment |
 |---|---|
-| Quick capture | White card, border, medium radius, 1rem padding (`{components.quick-capture}`) |
-| Primary button | Blue fill, white text, small radius (`{components.primary-button}`) |
-| Item row | White surface, border, medium radius, 1rem padding (`{components.item-row}`) |
-| Type label | Blue text (`{components.type-label}`) |
-| Form control | Full-width field with gray-blue border and small radius (`{components.form-control}`) |
+| Quick capture | Open, paper-toned region with clear separation rules; visually primary on Today and Inbox (`{components.quick-capture}`) |
+| Capture controls | Understated underline/bottom border; keep the suggested type label and selected value visible before Add (`{components.capture-control}`) |
+| Primary action | Dark ink-brown fill with white text; reserve for the main form action (`{components.primary-button}`) |
+| Item row | Unfilled row separated by a fine rule; body and type lead, dates and membership follow (`{components.item-row}`) |
+| Tag chip | Small, rectangular, low-contrast surface with readable ink; never a pill or the only cue (`{components.tag-chip}`) |
+| Type label | Quiet clay/ink accent, distinct from body content (`{components.type-label}`) |
 
-This describes the current implementation only; component styling and hierarchy should be revisited after the user picks a visual direction.
+Use this direction across Today, Inbox, Edit, Lists, and Notification settings. Behavioral rules remain in [EXPERIENCE.md](./EXPERIENCE.md); visual styling must not move tags or list membership into quick capture or change the one-Add type correction flow.
 
 ## Do's and Don'ts
 
 | Do | Don't |
 |---|---|
-| Keep the current tokens provisional until a visual direction is chosen | Treat observed CSS as confirmed brand identity |
-| Preserve clear distinctions between primary actions, secondary actions, and destructive actions | Let Delete compete with capture or task completion |
+| Keep capture visually first and organization metadata secondary | Let filters, tags, or list controls compete with capture |
+| Use serif headings and sans-serif reading/control text | Set long item content or controls in decorative serif type |
+| Use warm paper, dark ink, quiet separators, and restrained clay emphasis | Treat the old blue stylesheet as the selected direction |
+| Keep keyboard focus, errors, empty states, and selected states visibly legible | Rely on color alone or use low-contrast text for quietness |
+| Preserve compact, responsive item scanning | Add shadows, gradients, pill-heavy UI, or dashboard-style decoration |
diff --git a/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md
index 0ce757b..f692644 100644
--- a/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md
+++ b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/EXPERIENCE.md
@@ -1,7 +1,7 @@
 ---
 title: "Student notes and todos ? experience contract"
 status: final
-updated: "2026-12-04"
+updated: "2026-12-09"
 sources:
   - ../epic-student-notes-todos.md
   - ../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
@@ -14,9 +14,9 @@ companions:
 
 ## Foundation
 
-Responsive, local single-student web app using Django-rendered pages. No login is required. The core promise is fast capture followed by dependable retrieval and action?not guaranteed push delivery. Keep students' content on the local app; no external classification is introduced. The app has no inherited UX design system; [DESIGN.md](./DESIGN.md) is an observed, provisional baseline.
+Responsive, local single-student web app using Django-rendered pages. No login is required. The core promise is fast capture followed by dependable retrieval and action?not guaranteed push delivery. Keep students' content on the local app; no external classification is introduced. The app has no inherited UX design system; [DESIGN.md](./DESIGN.md) is the selected epic-level Study Ledger direction.
 
-The protagonist is the student role from the epic; no individual persona name or demographics were supplied. **Spines win on conflict:** this EXPERIENCE.md governs behavior; DESIGN.md governs only the current, provisional visual baseline. Product decisions in the [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md) govern tags and lists; this contract maps them to screens and interactions.
+The protagonist is the student role from the epic; no individual persona name or demographics were supplied. **Spines win on conflict:** this EXPERIENCE.md governs behavior; DESIGN.md governs visual treatment. Product decisions in the [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md) govern tags and lists; this contract maps them to screens and interactions.
 
 ## Information Architecture
 
@@ -87,11 +87,11 @@ Controls have programmatic labels and keyboard operation; focus is visible and f
 
 ## Responsive & Platform
 
-The current app is a responsive web app. On narrow screens, stack navigation and item actions, keep controls usable without horizontal scrolling, and preserve the same route/content hierarchy. The current CSS switches layout at 600px; whether to retain that breakpoint or refine it remains open.
+The current app is a responsive web app. On narrow screens, stack navigation and item actions, keep controls usable without horizontal scrolling, and preserve the same route/content hierarchy. The existing 600px breakpoint may be refined during styling; the contract requires responsive behavior, not a fixed breakpoint.
 
 ## Inspiration & Anti-patterns
 
-The user chose lo-fi wireframes first and provided no visual reference. The current stylesheet is an implementation baseline only. Avoid committing to a new brand aesthetic until the user reacts to concrete options.
+The user chose lo-fi wireframes first, then selected **Study Ledger**: warm paper, quiet serif headings, practical sans-serif controls, and restrained ink-and-clay accents. See [DESIGN.md](./DESIGN.md) for the visual contract. No external reference was supplied; the current stylesheet is implementation history, not the visual baseline.
 
 Reject: mandatory separate type confirmation; appointment, tags, or list fields in the initial capture form; false notification guarantees; hidden missed reminders; accidental duplicate schedules; destructive actions styled like primary actions.
 
diff --git a/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md
index 5bd0717..0834154 100644
--- a/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md
+++ b/_bmad-output/epic-student-notes-todos/ux-epic-student-notes-and-todos/ux-epic-student-notes-and-todos.md
@@ -3,7 +3,7 @@ title: "Student notes and todos ? epic UX design"
 template: ux-epic
 status: final
 created: "2026-12-04"
-updated: "2026-12-04"
+updated: "2026-12-09"
 sources:
   - ../epic-student-notes-todos.md
   - ../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md
@@ -11,6 +11,7 @@ sources:
   - ../tickets/story-capture-and-receive-an-appointment-reminder.md
   - ../tickets/story-capture-and-correct-notes-and-tasks.md
   - ../tickets/story-review-and-complete-actionable-items.md
+  - ../tickets/story-organize-items-with-tags-and-lists.md
   - ../../../organizer/templates/organizer/base.html
   - ../../../organizer/templates/organizer/inbox.html
   - ../../../organizer/templates/organizer/today.html
@@ -42,11 +43,11 @@ companions:
 
 ## Context and inherited system
 
-This epic serves students who need one quick place to capture notes, tasks, and appointment reminders, then find the actionable items again. The settled scope is in the [epic](../epic-student-notes-todos.md), [product requirements](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md), and [architecture](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md); the three built journeys are [appointment reminders](../tickets/story-capture-and-receive-an-appointment-reminder.md), [capture and type correction](../tickets/story-capture-and-correct-notes-and-tasks.md), and [Today/Upcoming](../tickets/story-review-and-complete-actionable-items.md).
+This epic serves students who need one quick place to capture notes, tasks, and appointment reminders, then find the actionable items again. The settled scope is in the [epic](../epic-student-notes-todos.md), [product requirements](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md), and [architecture](../arch-epic-student-notes-todos/arch-epic-student-notes-todos.md); the four built journeys are [appointment reminders](../tickets/story-capture-and-receive-an-appointment-reminder.md), [capture and type correction](../tickets/story-capture-and-correct-notes-and-tasks.md), [Today/Upcoming](../tickets/story-review-and-complete-actionable-items.md), and [tag/list organization](../tickets/story-organize-items-with-tags-and-lists.md).
 
-No parent UX `DESIGN.md` or `EXPERIENCE.md` was found. This run therefore defines a local experience contract and a compact, provisional design token reference. The shipped Django-rendered pages currently use a simple blue/white layout, captured in [the current stylesheet](../../../organizer/static/organizer/app.css); it is evidence of the implementation, not a confirmed brand direction.
+No parent UX `DESIGN.md` or `EXPERIENCE.md` was found. This run therefore defines an epic-local experience contract and visual system. The shipped Django-rendered pages currently use a simple blue/white layout, captured in [the current stylesheet](../../../organizer/static/organizer/app.css); it is implementation history, not the selected visual direction.
 
-The user chose to explore **lo-fi flows and wireframes first**. Visual inspiration and the final styled direction are not yet supplied.
+The user first chose **lo-fi flows and wireframes**, then selected **Study Ledger**: warm paper, quiet serif headings, practical sans-serif controls, and restrained ink-and-clay accents. No external visual reference was supplied; the direction was chosen from a comparison of the same capture and Today content in three distinct treatments.
 
 ## Screens and IA
 
@@ -58,7 +59,7 @@ The user chose to explore **lo-fi flows and wireframes first**. Visual inspirati
 | Lists | `/lists/`, `/lists/<id>/` | Create and open user lists containing mixed item types; manage membership from Edit item | R1, R2 / E01-FR-08 |
 | Notification settings | `/settings/notifications/` | Understand notification availability and enable/disable this browser's subscription | R3 / E01-FR-05 |
 
-Today and Inbox share the same quick-capture entry point. After text entry, a deterministic type is preselected and may be changed before the same Add action saves it; there is no separate type-confirmation step. Appointment and task timing, tags, and list assignment stay out of quick capture so organization does not slow the initial save. The fixed tag catalog, all-type eligibility, multi-tag assignment, OR filter rule, mixed-type lists, and one-list-per-item limit follow the settled [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md#functional-requirements).
+Today and Inbox share the same quick-capture entry point. The deterministic type suggestion updates with draft text until manually changed; a manual choice persists as the text changes, and clearing the draft resets it to Note. Reminder cues take precedence over task cues; ambiguous content and a date alone default to Note. One Add action saves the final selection, with no separate type-confirmation step. Appointment and task timing, tags, and list assignment stay out of quick capture so organization does not slow the initial save. The fixed tag catalog, all-type eligibility, multi-tag assignment, OR filter rule, mixed-type lists, and one-list-per-item limit follow the settled [PRD](../prd-epic-student-notes-todos/prd-epic-student-notes-todos.md#functional-requirements).
 
 ## Flows and journeys
 
@@ -91,9 +92,9 @@ An unchanged reminder edit is idempotent. A changed schedule recalculates its no
 
 ## Component and visual deltas
 
-Keep Quick capture the dominant, low-friction entry point on Today and Inbox. Its type control displays the deterministic suggestion before submission; leaving it unchanged saves that type, while choosing another type corrects it in the same form. Item rows show type, relevant timing/state, saved tag chips, and list membership where present; Edit remains available and destructive Delete does not compete with capture or completion. Inbox tag filters accept multiple catalog tags and match any selected tag. Edit provides multi-tag assignment and a single list selector; a Lists surface creates lists and shows their mixed-type contents. Edit conditionally reveals task due or reminder appointment/lead fields. Notification settings separate current status from explicit Enable/Disable actions.
+Keep Quick capture the dominant, low-friction entry point on Today and Inbox. Its type control displays the deterministic suggestion before submission; leaving it unchanged saves that type, while choosing another type corrects it in the same form. Item rows show type, relevant timing/state, saved tag chips, and list membership where present; Edit remains available and destructive Delete does not compete with capture or completion. Inbox tag filters accept multiple catalog tags and match any selected tag. Edit provides multi-tag assignment and a single list selector; Lists remains a main-navigation destination for creating and viewing mixed-type lists. Edit conditionally reveals task due or reminder appointment/lead fields. Notification settings separate current status from explicit Enable/Disable actions.
 
-The lo-fi board preserves these concepts while leaving a new visual direction undecided. The companion [DESIGN.md](./DESIGN.md) records current CSS tokens as a provisional baseline only; it is not authorization to redesign the brand.
+Apply Study Ledger from the companion [DESIGN.md](./DESIGN.md): warm paper surfaces, serif headings, sans-serif controls and body copy, restrained ink actions, and quiet separators. Keep Quick capture visually primary while tags and list membership remain scannable secondary metadata. This direction changes visual treatment only; type suggestion, organization placement, filtering, and save/recovery behavior remain governed by [EXPERIENCE.md](./EXPERIENCE.md) and the PRD.
 
 ## Microcopy and accessibility
 
@@ -116,15 +117,14 @@ Make every control keyboard reachable and programmatically labeled; associate va
 ## Mockups and visual references
 
 - [Lo-fi flow board](./wireframes/lofi-flow-board.html) ? Today, Inbox/tag filter, item edit/tag and list selection, Lists, and notification settings. Its state controls cover empty/no-match views, capture validation, missed reminder, denied permission, and pending notification setup.
-- No external visual references have been supplied.
+- The selected Study Ledger style is documented in [DESIGN.md](./DESIGN.md); no external visual references were supplied.
 
 ## System impact and deferred
 
-No parent UX system exists to inherit from. Keep this design scoped to the current epic. The local [DESIGN.md](./DESIGN.md) is a provisional record of shipped CSS, not a parent-system proposal. Tag and list rules are settled in PRD E01-FR-06?08. The current shipped UI does not yet expose these controls; this contract describes the target experience rather than claiming they are implemented. The linked capture story still describes type correction after capture, so reconcile that ticket to the PRD's pre-save selection before implementation.
+No parent UX system exists to inherit from. Keep this design scoped to the current epic. The local [DESIGN.md](./DESIGN.md) is the selected epic-level visual contract, not a parent-system proposal. Tag and list rules are settled in PRD E01-FR-06?08 and are present in the shipped UI. All four built story plans?[reminders](../tickets/story-capture-and-receive-an-appointment-reminder-plan.md), [capture/type correction](../tickets/story-capture-and-correct-notes-and-tasks-plan.md), [Today/Upcoming](../tickets/story-review-and-complete-actionable-items-plan.md), and [organization](../tickets/story-organize-items-with-tags-and-lists-plan.md)?now include scoped review criteria for any follow-up visual styling.
 
 ## Open questions
 
-- **Visual direction:** Owner: user. No aesthetic reference was supplied; the companion DESIGN.md records shipped CSS only. Revisit before a styled refresh or new visual tokens.
-- [ASSUMPTION: The type suggestion updates as draft text changes until the student manually changes it; that override remains selected for the draft, and clearing the text resets it to Note.]
-- [ASSUMPTION: Tags and list membership are assigned after capture through Edit item, and Lists is a main-navigation destination. Confirm these interaction placements before implementation.]
-- **Implementation handoff:** Owner: Product/Engineering. The linked capture story and current app predate the final type-before-save, tag, and list decisions; align their implementation criteria with this contract and PRD E01-FR-01?02, E01-FR-06?08.
+- No open interaction-placement or visual-direction decisions remain. The agreed type suggestion behavior and tag/list placement match the epic's recorded decisions and [EXPERIENCE.md](./EXPERIENCE.md).
+- **Exact microcopy:** Owner: user. The copy table is proposed; revisit during the next styled-screen review if the wording needs adjustment.
+- **Implementation handoff:** Owner: Product/Engineering. Follow-up visual styling should use the Study Ledger tokens and the review addenda in the four built story plans; preserve the behavior in PRD E01-FR-01?02 and E01-FR-06?08.
diff --git a/organizer/static/organizer/app.css b/organizer/static/organizer/app.css
index a0f3e2e..40efeef 100644
--- a/organizer/static/organizer/app.css
+++ b/organizer/static/organizer/app.css
@@ -1,32 +1,216 @@
-:root { color-scheme: light; font-family: system-ui, sans-serif; color: #17212b; background: #f4f6f8; }
+:root {
+  color-scheme: light;
+  --paper: #fbf8f0;
+  --surface: #fffdf7;
+  --surface-muted: #f4efe4;
+  --ink: #282d29;
+  --ink-secondary: #625a4f;
+  --action: #59452b;
+  --on-action: #ffffff;
+  --clay: #a43b2c;
+  --border: #d5ccbb;
+  --control-border: #80715f;
+  --focus: #826341;
+  --error: #8b2f27;
+  font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
+  font-size: 16px;
+  color: var(--ink);
+  background: var(--paper);
+}
+
 * { box-sizing: border-box; }
-body { margin: 0; }
-header { display: flex; justify-content: space-between; align-items: center; padding: 1rem max(1rem, calc((100% - 54rem) / 2)); background: #16324f; color: white; }
-header a { color: white; text-decoration: none; margin-right: 1rem; }
-.brand { font-weight: 700; }
-main { max-width: 54rem; margin: 2rem auto; padding: 0 1rem; }
-.capture, .entry, form.stacked, .filter-panel { background: white; border: 1px solid #d5dde5; border-radius: .6rem; padding: 1rem; }
-.capture textarea, .capture select, .stacked textarea, .stacked input, .stacked select, .filter-form select { display: block; width: 100%; max-width: 38rem; margin: .35rem 0 1rem; padding: .6rem; border: 1px solid #8797a8; border-radius: .3rem; font: inherit; }
-.filter-panel { margin: 1rem 0; }
+body { margin: 0; min-width: 0; background: var(--paper); }
+h1, h2, h3 {
+  font-family: Georgia, "Times New Roman", serif;
+  font-weight: 500;
+  line-height: 1.2;
+}
+h1 { margin: 0 0 1.5rem; font-size: 2rem; }
+h2 { margin: 1.5rem 0 0.75rem; font-size: 1.35rem; }
+a { color: var(--action); }
+a:hover { color: var(--clay); }
+a:focus-visible, button:focus-visible, input:focus-visible,
+textarea:focus-visible, select:focus-visible {
+  outline: 3px solid var(--focus);
+  outline-offset: 3px;
+}
+
+header {
+  display: flex;
+  justify-content: space-between;
+  align-items: baseline;
+  gap: 1.5rem;
+  padding: 1rem max(1rem, calc((100% - 54rem) / 2));
+  border-bottom: 1px solid var(--border);
+  background: var(--surface);
+}
+header a {
+  color: var(--ink);
+  text-decoration-thickness: 1px;
+  text-underline-offset: 0.2rem;
+}
+header nav { display: flex; flex-wrap: wrap; gap: 1rem; }
+header nav a { font-size: 0.875rem; font-weight: 600; }
+.brand {
+  flex: 0 0 auto;
+  font-family: Georgia, "Times New Roman", serif;
+  font-size: 1.25rem;
+  font-weight: 500;
+  text-decoration: none;
+}
+main {
+  max-width: 54rem;
+  margin: 0 auto;
+  padding: 2rem 1rem 3rem;
+}
+
+.capture, form.stacked, .filter-panel {
+  background: transparent;
+  border: 0;
+  border-top: 1px solid var(--border);
+  border-bottom: 1px solid var(--border);
+  border-radius: 0;
+  padding: 1rem;
+  background: var(--surface);
+}
+.capture { margin-bottom: 1.5rem; }
+.capture h2 { margin-top: 0; }
+.capture textarea,
+.capture select,
+.stacked textarea,
+.stacked input,
+.stacked select,
+.filter-form select {
+  display: block;
+  width: 100%;
+  max-width: 38rem;
+  margin: 0.35rem 0 1rem;
+  padding: 0.55rem 0.25rem;
+  border: 0;
+  border-bottom: 1px solid var(--control-border);
+  border-radius: 0;
+  background: var(--surface);
+  color: var(--ink);
+  font: inherit;
+}
+.capture textarea, .stacked textarea {
+  min-height: 4.5rem;
+  resize: vertical;
+  line-height: 1.5;
+}
+.capture select, .stacked select { max-width: 20rem; }
+.filter-panel { margin: 1rem 0 1.5rem; }
 .filter-panel h2 { margin-top: 0; }
-.filter-form label, .stacked > label { display: block; font-weight: 600; }
+.filter-form label, .stacked > label, .capture form > label {
+  display: block;
+  font-size: 0.875rem;
+  font-weight: 600;
+}
 .filter-form select[multiple] { min-height: 8rem; }
-.filter-form button, .filter-form a { margin: 0 .75rem .5rem 0; }
+.filter-form button, .filter-form a { margin: 0 0.75rem 0.5rem 0; }
 .filter-form a { display: inline-block; }
-button { padding: .55rem .85rem; border: 0; border-radius: .3rem; background: #1769aa; color: white; font: inherit; cursor: pointer; }
-.entries { list-style: none; padding: 0; }
-.entry { display: flex; gap: 1rem; justify-content: space-between; margin: .75rem 0; }
-.entry p { margin: .35rem 0; white-space: pre-wrap; }
-.kind { font-size: .85rem; font-weight: 700; color: #24577d; }
-.tag-list { display: flex; flex-wrap: wrap; gap: .4rem; list-style: none; padding: 0; margin: .5rem 0; }
-.tag-list li { padding: .15rem .5rem; border-radius: 1rem; background: #e8f0f6; color: #24577d; font-size: .85rem; }
+button {
+  min-height: 2.75rem;
+  padding: 0.65rem 1rem;
+  border: 1px solid var(--action);
+  border-radius: 0.125rem;
+  background: var(--action);
+  color: var(--on-action);
+  font: inherit;
+  font-weight: 600;
+  cursor: pointer;
+}
+button:hover { background: #493820; }
+button:active { background: #38291a; }
+
+.entries { list-style: none; padding: 0; margin: 0; }
+.entry {
+  display: flex;
+  gap: 1rem;
+  justify-content: space-between;
+  padding: 1rem 0;
+  border: 0;
+  border-top: 1px solid var(--border);
+  border-radius: 0;
+  background: transparent;
+}
+.entry:last-child { border-bottom: 1px solid var(--border); }
+.entry p { margin: 0.35rem 0; white-space: pre-wrap; }
+.kind {
+  display: block;
+  margin-bottom: 0.25rem;
+  font-size: 0.85rem;
+  font-weight: 700;
+  color: var(--clay);
+}
+.tag-list {
+  display: flex;
+  flex-wrap: wrap;
+  gap: 0.4rem;
+  list-style: none;
+  padding: 0;
+  margin: 0.5rem 0;
+}
+.tag-list li {
+  padding: 0.15rem 0.5rem;
+  border: 1px solid var(--border);
+  border-radius: 0.125rem;
+  background: var(--surface-muted);
+  color: var(--ink);
+  font-size: 0.85rem;
+}
 .list-index { padding-left: 1.25rem; }
-.list-index li { margin: .5rem 0; }
-.status, .hint, .empty { color: #526273; font-size: .92rem; }
-.errorlist { color: #a32121; }
-.actions { display: flex; align-items: flex-start; gap: .75rem; white-space: nowrap; }
+.list-index li { margin: 0.75rem 0; }
+.status, .hint, .empty { color: var(--ink-secondary); font-size: 0.92rem; }
+.errorlist, .error { color: var(--error); }
+.errorlist { margin: 0.25rem 0; }
+.actions {
+  display: flex;
+  align-items: flex-start;
+  flex-wrap: wrap;
+  gap: 0.75rem;
+  white-space: normal;
+}
 .actions form { display: inline; }
-.link-button { padding: 0; color: #1769aa; background: transparent; text-decoration: underline; }
-.message { background: #e4f4e9; padding: .75rem; border-radius: .3rem; }
-.error { color: #a32121; }
-@media (max-width: 600px) { header { display: block; } header nav { margin-top: .75rem; } .entry { display: block; } }
+.link-button {
+  min-height: auto;
+  padding: 0;
+  border: 0;
+  border-radius: 0;
+  background: transparent;
+  color: var(--ink-secondary);
+  font-weight: 400;
+  text-decoration: underline;
+  text-underline-offset: 0.15rem;
+}
+.link-button:hover { background: transparent; color: var(--clay); }
+.secondary-button {
+  border-color: var(--control-border);
+  background: var(--surface);
+  color: var(--ink);
+}
+.secondary-button:hover { background: var(--surface-muted); }
+.secondary-button:active { background: var(--border); }
+.message {
+  margin: 0 0 1rem;
+  padding: 0.75rem 0;
+  border-bottom: 1px solid var(--border);
+  background: transparent;
+  border-radius: 0;
+  color: var(--ink);
+}
+.list-create { margin-bottom: 1.5rem; }
+
+@media (max-width: 600px) {
+  header { display: block; }
+  header nav { margin-top: 0.75rem; gap: 0.75rem 1rem; }
+  main { padding-top: 1.25rem; }
+  h1 { font-size: 1.75rem; }
+  .entry { display: block; }
+  .entry .actions { margin-top: 0.75rem; }
+  .actions { width: 100%; flex-direction: column; align-items: flex-start; }
+  .capture, form.stacked, .filter-panel { padding: 0.75rem 0; background: transparent; }
+  .filter-form button, .filter-form a { display: block; width: fit-content; }
+  .capture textarea, .capture select, .stacked textarea,
+  .stacked input, .stacked select, .filter-form select { max-width: none; }
+}
diff --git a/organizer/static/organizer/app.js b/organizer/static/organizer/app.js
index dbe2384..3abe3a8 100644
--- a/organizer/static/organizer/app.js
+++ b/organizer/static/organizer/app.js
@@ -126,6 +126,9 @@
     }
     enable.addEventListener("click", async function () {
       reportError("");
+      enable.disabled = true;
+      disable.disabled = true;
+      status.textContent = "Enabling notifications?";
       try {
         if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
           throw new Error("This browser does not support background notifications. Your reminders remain in the inbox.");
@@ -152,6 +155,10 @@
         status.textContent = "Notifications are enabled for this browser.";
       } catch (exception) {
         reportError(exception.message || "Notifications could not be enabled.");
+        status.textContent = "Notifications are not enabled.";
+      } finally {
+        enable.disabled = false;
+        disable.disabled = false;
       }
     });
     disable.addEventListener("click", async function () {
diff --git a/organizer/templates/organizer/base.html b/organizer/templates/organizer/base.html
index 8e1a688..0d042b2 100644
--- a/organizer/templates/organizer/base.html
+++ b/organizer/templates/organizer/base.html
@@ -4,13 +4,13 @@
 <head>
   <meta charset="utf-8">
   <meta name="viewport" content="width=device-width, initial-scale=1">
-  <title>{% block title %}Notes &amp; reminders{% endblock %}</title>
+  <title>{% block title %}Study Ledger{% endblock %}</title>
   <link rel="stylesheet" href="{% static 'organizer/app.css' %}">
   <script defer src="{% static 'organizer/app.js' %}"></script>
 </head>
 <body>
   <header>
-    <a class="brand" href="{% url 'organizer:today' %}">Notes &amp; reminders</a>
+    <a class="brand" href="{% url 'organizer:today' %}" aria-label="Study Ledger, Today">Study Ledger</a>
     <nav aria-label="Main navigation">
       <a href="{% url 'organizer:today' %}">Today</a>
       <a href="{% url 'organizer:inbox' %}">Inbox</a>
diff --git a/organizer/templates/organizer/inbox.html b/organizer/templates/organizer/inbox.html
index 55fc54e..407eaf4 100644
--- a/organizer/templates/organizer/inbox.html
+++ b/organizer/templates/organizer/inbox.html
@@ -1,5 +1,5 @@
 {% extends "organizer/base.html" %}
-{% block title %}Inbox ? Notes &amp; reminders{% endblock %}
+{% block title %}Inbox ? Study Ledger{% endblock %}
 {% block content %}
   <h1>Inbox</h1>
   {% include "organizer/partials/capture_form.html" %}
diff --git a/organizer/templates/organizer/item_edit.html b/organizer/templates/organizer/item_edit.html
index 2d4e391..074bffd 100644
--- a/organizer/templates/organizer/item_edit.html
+++ b/organizer/templates/organizer/item_edit.html
@@ -1,5 +1,5 @@
 {% extends "organizer/base.html" %}
-{% block title %}Edit item ? Notes &amp; reminders{% endblock %}
+{% block title %}Edit item ? Study Ledger{% endblock %}
 {% block content %}
   <h1>Edit item</h1>
   <form method="post" class="stacked" data-appointment-utc="{{ appointment_utc }}" data-due-utc="{% if entry.due_at %}{{ entry.due_at|date:'c' }}{% endif %}" data-saved-times="{% if saved_times %}true{% else %}false{% endif %}">
diff --git a/organizer/templates/organizer/list_detail.html b/organizer/templates/organizer/list_detail.html
index b0cc7fd..3701fea 100644
--- a/organizer/templates/organizer/list_detail.html
+++ b/organizer/templates/organizer/list_detail.html
@@ -1,5 +1,5 @@
 {% extends "organizer/base.html" %}
-{% block title %}{{ organizer_list.name }} ? Lists{% endblock %}
+{% block title %}{{ organizer_list.name }} ? Lists ? Study Ledger{% endblock %}
 {% block content %}
   <p><a href="{% url 'organizer:lists' %}">All lists</a></p>
   <h1>{{ organizer_list.name }}</h1>
diff --git a/organizer/templates/organizer/lists.html b/organizer/templates/organizer/lists.html
index 5cb01d4..3f570db 100644
--- a/organizer/templates/organizer/lists.html
+++ b/organizer/templates/organizer/lists.html
@@ -1,5 +1,5 @@
 {% extends "organizer/base.html" %}
-{% block title %}Lists ? Notes &amp; reminders{% endblock %}
+{% block title %}Lists ? Study Ledger{% endblock %}
 {% block content %}
   <h1>Lists</h1>
   <section class="list-create" aria-labelledby="create-list-heading">
diff --git a/organizer/templates/organizer/notification_settings.html b/organizer/templates/organizer/notification_settings.html
index 8160617..0db6531 100644
--- a/organizer/templates/organizer/notification_settings.html
+++ b/organizer/templates/organizer/notification_settings.html
@@ -1,5 +1,5 @@
 {% extends "organizer/base.html" %}
-{% block title %}Notification settings{% endblock %}
+{% block title %}Notification settings ? Study Ledger{% endblock %}
 {% block content %}
   <h1>Browser notifications</h1>
   <p>Enable notifications for this browser. Permission is requested only after you choose Enable.</p>
@@ -10,7 +10,7 @@
   {% csrf_token %}
   <div class="actions" data-renew-required="{% if disabled_count %}true{% else %}false{% endif %}">
     <button type="button" id="enable-notifications">Enable notifications</button>
-    <button type="button" id="disable-notifications">Disable this browser</button>
+    <button type="button" class="secondary-button" id="disable-notifications">Disable this browser</button>
   </div>
   <p id="notification-error" class="error" role="alert"></p>
   <p class="hint">Background delivery requires an awake computer, a running worker, a supported browser, network access, and notification permission. Reminders remain in your inbox if delivery is unavailable.</p>
diff --git a/organizer/templates/organizer/partials/capture_form.html b/organizer/templates/organizer/partials/capture_form.html
index 523d315..ef3fd9b 100644
--- a/organizer/templates/organizer/partials/capture_form.html
+++ b/organizer/templates/organizer/partials/capture_form.html
@@ -4,7 +4,7 @@
     {% csrf_token %}
     {{ capture_form.body }}
     {% for error in capture_form.body.errors %}<p class="error">{{ error }}</p>{% endfor %}
-    <label for="{{ capture_form.kind.id_for_label }}">{{ capture_form.kind.label }}</label>
+    <label for="{{ capture_form.kind.id_for_label }}">Suggested type</label>
     {{ capture_form.kind }}
     {{ capture_form.kind_overridden }}
     {% for error in capture_form.kind.errors %}<p class="error">{{ error }}</p>{% endfor %}
diff --git a/organizer/templates/organizer/today.html b/organizer/templates/organizer/today.html
index 67a2926..238c70d 100644
--- a/organizer/templates/organizer/today.html
+++ b/organizer/templates/organizer/today.html
@@ -1,5 +1,5 @@
 {% extends "organizer/base.html" %}
-{% block title %}Today ? Notes &amp; reminders{% endblock %}
+{% block title %}Today ? Study Ledger{% endblock %}
 {% block content %}
   <h1>Today and upcoming</h1>
   {% include "organizer/partials/capture_form.html" %}
diff --git a/organizer/tests/app.test.cjs b/organizer/tests/app.test.cjs
index 097a850..3d707a4 100644
--- a/organizer/tests/app.test.cjs
+++ b/organizer/tests/app.test.cjs
@@ -4,6 +4,18 @@ const path = require("node:path");
 const test = require("node:test");
 const vm = require("node:vm");
 
+test("Study Ledger stylesheet is warm-paper and has responsive item stacking", () => {
+  const css = fs.readFileSync(
+    path.join(__dirname, "..", "static", "organizer", "app.css"),
+    "utf8",
+  );
+
+  assert.match(css, /--paper:\s*#fbf8f0/);
+  assert.match(css, /Georgia,\s*"Times New Roman",\s*serif/);
+  assert.match(css, /@media \(max-width:\s*600px\)/);
+  assert.match(css, /\.entry\s*\{[^}]*display:\s*block;/s);
+});
+
 const source = fs.readFileSync(
   path.join(__dirname, "..", "static", "organizer", "app.js"),
   "utf8",
diff --git a/organizer/tests/test_classification_capture.py b/organizer/tests/test_classification_capture.py
index 269c8f0..d2e2903 100644
--- a/organizer/tests/test_classification_capture.py
+++ b/organizer/tests/test_classification_capture.py
@@ -23,6 +23,12 @@ class ClassificationTests(TestCase):
 
 
 class CaptureViewTests(TestCase):
+    def test_study_ledger_shell_and_capture_copy_render(self):
+        response = self.client.get(reverse("organizer:today"))
+        self.assertContains(response, "Study Ledger")
+        self.assertContains(response, "Suggested type")
+        self.assertContains(response, "Choose a type now; reminders can be timed afterward.")
+
     def test_inbox_today_and_notification_settings_render(self):
         for route in (
             reverse("organizer:today"),

