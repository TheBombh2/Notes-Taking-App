---
title: "Positioning — Study Ledger"
template: positioning
version: 1.2.0
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - company/company.md
  - _bmad-output/epic-student-notes-todos/startup-diagnostic-study-ledger/startup-diagnostic-study-ledger.md
  - README.md
---

# Positioning — Study Ledger

> **Evidence status (2026-12-09):** Study Ledger has 0 external users and 0 paying customers. This positioning is a working hypothesis to test during the 5-student live trial due **2026-12-16**.

## Competitive alternatives

| Alternative | Why a CS student picks it | Where it falls short for our best-fit student |
|---|---|---|
| **3–4 tool pile** (Apple Notes / Keep / Notion + Google Calendar / Moodle / Canvas + Todoist / WhatsApp self-messages) | Free (`$0/month`), already installed, zero setup | Fragmented—deadlines buried in lecture notes or chats slip without a reminder; hours/deadlines lost unmeasured |
| **ChatGPT / Notion AI (cloud)** | Strong models, instant browser tab | Costs `$10–$20/month` on paid tiers, sends unpublished coursework and personal schedules to third-party servers, fails offline on trains or in basement labs |
| **Obsidian (local Markdown)** | Offline-first, free, popular with technical students | `[ASSUMPTION: No built-in local LLM chat or OS push reminder worker without installing and maintaining third-party plugins]` |

## Unique value
- **Capture-first notes and timezone-aware push reminders in one local SQLite store:** Captures save immediately before appointment details are requested, and a local background worker dispatches Web Push reminders with verifiable `accepted_at` delivery logging. *Proof:* Implemented in Django + SQLite (`README.md`, `ReminderSchedule`).
- **Offline, zero-cloud-cost local AI (`qwen3:1.7b` via Ollama) with graceful degradation:** Prompts never leave the student's machine, and if Ollama is stopped or unavailable, notes, tasks, and reminders remain 100% usable. *Proof:* Local-only Ollama integration (`README.md`). `[ASSUMPTION: Runs smoothly in ~2 GB RAM on an 8 GB laptop—unbenchmarked, to be measured by 2026-12-16.]`
- **Zero subscription fee and zero cloud data leakage:** Replaces `$10–$20/month` cloud AI subscriptions while keeping unpublished thesis notes, lab logs, and personal schedules strictly inside local `db.sqlite3`.

## Best-fit customer
- **Role & hardware:** Computer Science, Data Science, or Engineering university student using an older or budget **8 GB RAM** Windows laptop (current background reminder worker uses Windows Task Scheduler; Linux worker parity is not yet built).
- **Triggering situation:** Regularly studies on trains, in basement labs, or in dorms with unreliable Wi-Fi; currently splits lecture notes, LMS deadlines, tasks, and AI queries across 3–4 tools.
- **Why they adopt:** Already uses Python, Git, or VS Code, making a one-time `ollama pull qwen3:1.7b` low friction compared to paying `$20/month` or uploading unpublished coursework to cloud AI. `[ASSUMPTION: Validated only by team insight so far; 0 external students interviewed yet—to be tested in the 2026-12-16 trial.]`

## Market category
- **Category:** **Offline AI study planner**
- **Why this category:** Combines two terms students and graders already understand (*study planner* + *offline AI*), setting the right expectation (notes + deadlines + local AI) without the education cost of inventing a new category name. `[ASSUMPTION: Students immediately map "offline AI study planner" to Study Ledger's note-to-reminder workflow without confusion.]`

## Positioning statement
For Computer Science, Data Science, and Engineering students on budget 8 GB RAM laptops who juggle lecture notes, deadlines, and AI across 3–4 cloud apps in low-Wi-Fi environments, **Study Ledger** is an **offline AI study planner** that unifies capture-first notes, timezone-aware push reminders, and local `qwen3:1.7b` AI chat in one lightweight SQLite app. Unlike Notion AI, ChatGPT tabs, or fragmented free note and calendar tools, it runs 100% locally with zero cloud fees, zero data leakage, and full usability even when Wi-Fi or the LLM is off. *(Internal team reference—not customer copy.)*

## One-liner
> **Study Ledger is an offline AI study planner that turns lecture notes into timezone-aware reminders on an 8 GB laptop—with zero cloud costs and zero data leaving your machine.**

- **Used across:** 3-minute grading pitch opening, repository README, and live trial onboarding.
- **Unresolved assumptions (deferred to 2026-12-16 5-student live trial, owner: Belal Salem):** Obsidian plugin friction; `~2 GB RAM` benchmark on an 8 GB laptop; 0 external student interviews so far; student clarity on "offline AI study planner" category.
