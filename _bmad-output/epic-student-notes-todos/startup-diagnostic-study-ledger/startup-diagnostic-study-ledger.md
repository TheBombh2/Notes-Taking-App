---
title: "Startup Diagnostic — Study Ledger"
template: startup-diagnostic
version: 1.2.0
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - README.md
---

# Startup Diagnostic — Study Ledger

## Stage
- **Current stage (2026-12-09):** Built product, **0 external users**, **0 paying customers** (tested only by the 3-person student team: Habib Rahat, Belal Salem, Phat Duong).
- **Sections applied:** `Demand`, `Status quo`, `Who needs it most`, `Smallest paid version`, `What the answers show`, and `Assignment`.
- **Sections omitted:** `What surprised you` and `Three years out` (both require external users or paying customers).

## Demand
- **Founder answer:** "I don't have that person yet."
- **Evidence:** None yet—no external student has paid, committed, or given up time/effort to adopt Study Ledger as of 2026-12-09.

## Status quo
- **Current workaround (founder's words):** Most university students juggle 3–4 separate tools at once: Apple Notes / Google Keep / Notion for lecture notes, Google Calendar or the university LMS (Moodle/Canvas) for assignment dates, Todoist / Microsoft To Do / WhatsApp self-messages for quick tasks, and ChatGPT in a browser tab for summarizing or organizing text.
- **Known costs:**
  - **Money:** `$0/month` on free tiers, or `~$10–$20/month` if paying for Notion AI or ChatGPT Plus.
  - **Risk & friction:** Fragmentation across 3–4 apps causes deadlines buried in notes or chats to slip without a reminder; pasting personal schedules or unpublished coursework into cloud AI raises privacy concerns and fails when campus/train Wi-Fi drops.
- **Open questions (not yet measured):** Exact hours lost per week and exact percentage of missed deadlines caused by tool fragmentation (to be gathered in student interviews).

## Who needs it most
- **Target person (founder's words):** A Computer Science, Data Science, or Engineering student working on an older or budget 8 GB RAM Windows/Linux laptop who regularly studies on trains, in basement labs, or in dorms with unreliable Wi-Fi—and is already comfortable running terminal tools or local dev environments (Python, Git, VS Code).
- **Why it is urgent for them:**
  - **Hardware & connectivity:** Heavy Electron/browser tabs (Notion AI, ChatGPT) stall offline or choke an 8 GB laptop; a lightweight local SQLite web app paired with `qwen3:1.7b` runs offline in ~2 GB of RAM.
  - **Privacy & zero-cost AI:** Technical students dislike paying `$20/month` for AI subscriptions or uploading unpublished thesis notes, lab logs, and personal schedules to third-party servers, and running `ollama pull qwen3:1.7b` once is low friction for them.
- **Evidence:** Specific enough to pick out of a room, though no individual classmate is named yet and the `~2 GB RAM` figure has not been formally benchmarked on a target 8 GB laptop.

## Smallest paid version
- **Founder's view:** Individual CS students will not pay directly for a basic web app when they can run the open-source repo for free or use free tiers of Obsidian/Notion.
- **Smallest realistic paid offers:**
  1. **$9 one-time "Zero-Setup Desktop Bundle":** A pre-packaged Windows/Linux installer bundling Study Ledger, the background reminder worker, and the pre-tuned `qwen3:1.7b` Ollama runtime so students skip manual setup—first offered to **final-year thesis or exam-prep students** (refined during read to non-CS thesis students, since CS students find `ollama pull` low-friction).
  2. **$150/semester department pilot:** Offered to a **university CS lab or study-skills program** that wants an offline, GDPR-compliant AI study planner with zero cloud data leakage.
- **Evidence:** Both offers and prices are untested hypotheses; no student or department has been asked to pay yet.

## What the answers show
- **Rests on evidence:**
  - **Working local-first product:** Django + SQLite + Ollama (`qwen3:1.7b`) app with timezone-aware reminders, Windows Task Scheduler worker + Web Push, and graceful degradation when Ollama is unavailable.
  - **Realistic view of competition:** Free Apple Notes / Notion / Google Calendar / ChatGPT tabs are the real baseline, and individual CS students are unlikely to pay a monthly SaaS fee for a basic web app.
  - **Findable ICP:** CS, Data Science, and Engineering students on 8 GB RAM laptops studying offline (trains, basement labs, shaky dorm Wi-Fi) who already use Python, Git, or VS Code.
- **Rests on hope (weak points):**
  - **Zero external student usage:** 0 external users, 0 paying customers, and nobody outside the 3-person team has replaced their workflow with Study Ledger for a full study week.
  - **Unverified technical claims:** Hours/deadlines lost to fragmentation are unmeasured, the `~2 GB RAM` footprint is not yet benchmarked on an 8 GB laptop, and the Task Scheduler reminder worker in [README.md](../../../README.md) is currently Windows-only (no Linux parity yet).
  - **Wedge tension:** Because CS students find `ollama pull` low-friction, a `$9` zero-setup installer fits non-CS thesis students better, while the `$150/semester` offline/GDPR pilot fits university departments.
- **The one question that matters most now:** Will a real student outside the team actually switch to Study Ledger for one full study week—using the offline AI + reminder loop—and miss it if it disappeared?
- **Founder alignment:** Founder agreed with the read and confirmed zero external student usage and unverified 8 GB RAM / Linux parity as the two biggest gaps before grading or rollout.

## Assignment
- **Task:** Recruit **5 CS, Data Science, or Engineering classmates** outside the project team on Windows laptops. Watch each student install Study Ledger + `qwen3:1.7b` (recording actual setup time and peak RAM on an 8 GB machine) and ask them to capture real lecture notes and at least 3 upcoming assignment reminders over 5 days.
- **Due date:** **2026-12-16** (owner: Belal Salem / Study Ledger team).
- **Result that would change the plan:**
  - **Hold course (pass):** At least **3 of 5** students are still logging notes/reminders unprompted on Day 5, and at least **2** say they would be annoyed if Study Ledger disappeared.
  - **Change the plan (fail):** Fewer than **2 of 5** stick past Day 2—stop adding features and pivot the wedge (package a zero-setup installer for non-CS thesis students or pursue the `$150/semester` offline/GDPR department pilot).
- **Follow-on templates:** Use `validation-experiment` to formalize the 5-day test protocol with pass/fail logging, and `customer-interview-script` for the 10-minute post-trial debrief.
