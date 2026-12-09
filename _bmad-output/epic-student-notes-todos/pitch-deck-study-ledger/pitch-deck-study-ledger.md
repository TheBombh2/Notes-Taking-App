---
title: "Study Ledger — 3-Minute Grading Pitch"
template: pitch-deck
version: 1.3.0
status: final
created: "2026-12-09"
updated: "2026-12-09"
sources:
  - company/company.md
  - _bmad-output/epic-student-notes-todos/startup-diagnostic-study-ledger/startup-diagnostic-study-ledger.md
  - _bmad-output/epic-student-notes-todos/positioning-study-ledger/positioning-study-ledger.md
  - README.md
---

# Study Ledger — 3-Minute Grading Pitch

**Study Ledger is an offline AI study planner that turns lecture notes into timezone-aware reminders on an 8 GB laptop—with zero cloud costs and zero data leaving your machine.**

- **Presenters:** Habib Rahat, Belal Salem, Phat Duong
- **Format:** 3-minute grading pitch (180 seconds, 9 slides) followed by live demo and Q&A

> *(0:00–0:10 · 10s)* Hi everyone—we built **Study Ledger**, an offline AI study planner that turns lecture notes into timezone-aware reminders on an 8 GB laptop, with zero cloud costs and zero data leaving your machine.

## Table of Contents
- [Problem](#problem) — 0:10–0:35 (25s) · Fragmented stack, cloud fees, offline failure
- [Why now](#why-now) — 0:35–0:50 (15s) · Sub-2B local models finally fit budget student laptops
- [Solution](#solution) — 0:50–1:15 (25s) · Capture-first notes, Web Push reminders, local `qwen3:1.7b`
- [How it works](#how-it-works) — 1:15–1:45 (30s) · Local-first architecture diagram & delivery tracking
- [Traction](#traction) — 1:45–2:05 (20s) · Working build, measurable delivery logs, 5-student trial due 2026-12-16
- [Market and model](#market-and-model) — 2:05–2:25 (20s) · Beachhead ICP and two realistic paid wedges
- [Competition](#competition) — 2:25–2:40 (15s) · Why Study Ledger beats cloud AI and fragmented tools
- [Team](#team) — 2:40–2:50 (10s) · Habib Rahat, Belal Salem, Phat Duong
- [Ask](#ask) — 2:50–3:00 (10s) · Live demo walkthrough after the 3 minutes & 2026-12-16 trial

## Problem
**Technical students on budget laptops juggle 3–4 cloud apps that fail offline, leak coursework, or cost $10–$20/month.**

- **Fragmented stack:** Apple Notes / Keep / Notion + Google Calendar / Moodle / Canvas + Todoist / WhatsApp + ChatGPT tabs
- **Real friction:** Deadlines buried inside lecture notes slip without reminders; cloud AI breaks on trains, in basement labs, and in weak dorm Wi-Fi
- **Hardware & cost wall:** Heavy Electron tabs choke 8 GB laptops; Notion AI and ChatGPT Plus charge `$10–$20/month`
- **Honest gap:** Exact hours lost and missed-deadline rates are still unmeasured (to be captured in our 2026-12-16 student trial)

> *(0:10–0:35 · 25s)* Most university students juggle three or four apps at once—Notes or Notion for lectures, Moodle or Google Calendar for deadlines, WhatsApp self-messages for tasks, and ChatGPT in a browser tab. When you are a CS or Engineering student on an 8 GB laptop studying on a train or in a basement lab, that stack breaks: deadlines buried in notes slip, cloud AI stops working offline, and paid tiers cost ten to twenty dollars a month while sending unpublished coursework to third-party servers.

## Why now
**Small local models like `qwen3:1.7b` on Ollama finally make private, zero-cost AI practical on an 8 GB student laptop.**

- **Zero marginal AI cost:** Every prompt runs locally via Ollama—`$0` cloud API bills per student
- **Hardware fit:** Lightweight SQLite + `qwen3:1.7b` targets budget laptops instead of requiring cloud GPUs *(unbenchmarked `~2 GB RAM` target—to be measured on an 8 GB laptop by 2026-12-16)*
- **Developer-native habit:** CS, Data Science, and Engineering students already use Python, Git, and VS Code, making `ollama pull` low friction

> *(0:35–0:50 · 15s)* Two years ago, local AI needed a gaming GPU. Today, small models like `qwen3:1.7b` running on Ollama fit on an ordinary 8 GB student laptop—giving technical students private, offline AI at literally zero cloud cost per user.

## Solution
**One local-first Django + SQLite app unifies capture-first notes, timezone-aware push reminders, and offline AI that degrades gracefully.**

- **Capture first, organize second:** Thoughts save immediately to local `db.sqlite3` before appointment details are requested
- **Timezone-aware reminders:** Browser supplies IANA timezone; background worker dispatches Web Push notifications with verifiable `accepted_at` timestamps
- **Graceful degradation:** If Ollama is stopped or offline, Chat reports its state and notes, tasks, and reminders stay 100% usable

> *(0:50–1:15 · 25s)* Study Ledger replaces that 4-app pile with one local-first Django and SQLite web app. You capture a note first so nothing gets lost, attach a timezone-aware reminder with a 5-minute to 30-day lead, and chat with `qwen3:1.7b` completely offline. And if Ollama isn't running, the app never crashes—notes, tasks, and reminders keep working seamlessly.

## How it works
**All data, AI inference, and reminder dispatch stay on the student's machine—with transactional delivery tracking.**

```mermaid
flowchart LR
    U["Student Browser\n(IANA Timezone + Web Push)"] --> D["Django Web App\n(127.0.0.1:8000)"]
    D --> DB[("Local SQLite\ndb.sqlite3")]
    D -. "Local HTTP\n(graceful fallback)" .-> O["Ollama Runtime\nqwen3:1.7b"]
    W["Windows Task Scheduler\nsend_due_reminders (10s poll)"] --> DB
    W --> P["VAPID Web Push\n(logs accepted_at)"]
    P --> U
```

- **Local privacy:** SQLite database and VAPID keys never leave the host; CSRF-protected push registration
- **Reliability engineering:** Named Windows mutex prevents duplicate workers; transactional row claiming tracks `send_at` vs. `accepted_at` (99% within-60s provider-acceptance target)

> *(1:15–1:45 · 30s)* Here is how it works under the hood. The browser talks only to local Django and SQLite. Chat calls Ollama on localhost—zero external AI traffic. In the background, a Windows Task Scheduler worker acquires a named mutex, polls every ten seconds, claims due reminders transactionally, and sends VAPID Web Push notifications while logging exact `accepted_at` timestamps so delivery reliability is actually measurable.

## Traction
**Working local-first product built; 0 external users today—and a concrete 5-student live trial locked for 2026-12-16.**

- **Shipped today (2026-12-09):** Full local Django/SQLite app, Ollama `qwen3:1.7b` chat, VAPID Web Push, Windows Task Scheduler worker, and measurable delivery diagnostics
- **Honest demand status:** **0 external users**, **0 paying customers** (tested by our 3-person team only)
- **Next 7-day validation test (due 2026-12-16):** 5 CS/Engineering classmates on Windows laptops running Study Ledger for 5 days; **pass = ≥3/5 active on Day 5** + benchmarked 8 GB RAM footprint

> *(1:45–2:05 · 20s)* We want to be completely honest about where we are: we have a working, end-to-end local build with measurable push delivery, and zero external users yet. Rather than guessing, we locked in a concrete 5-student, 5-day live trial due December 16th—measuring real Day-5 retention and benchmarking exact RAM usage on an 8 GB laptop.

## Market and model
**Start free and open-source with CS students, then monetize convenience or institutional privacy.**

- **Beachhead ICP:** CS, Data Science, and Engineering students on 8 GB Windows laptops studying offline (current worker is Windows-only; Linux parity is next)
- **Why not student SaaS:** CS students will not pay monthly for a basic notes app when free tiers and our open-source repo exist
- **Two testable paid wedges (untested hypotheses):**
  1. **$9 one-time "Zero-Setup Desktop Bundle"** aimed at non-CS thesis students (bundled app + worker + `qwen3:1.7b`)
  2. **$150/semester department pilot** for university CS labs or study-skills programs needing offline, GDPR-compliant AI

> *(2:05–2:25 · 20s)* We aren't pretending CS students will pay a monthly subscription for a notes app. Our beachhead is free and open-source for technical students on 8 GB laptops. From there, we see two realistic paid paths to test: a nine-dollar one-time zero-setup desktop bundle for non-CS thesis students, or a $150-per-semester pilot for university departments that want an offline, GDPR-compliant study planner.

## Competition
**Study Ledger sits alone in the local-first + built-in offline AI + native push reminder corner.**

| Tool | Offline AI (`$0/mo`) | Built-in Push Reminders | Lightweight on 8 GB RAM |
|---|---|---|---|
| **3–4 Tool Pile** (Notes + Calendar + WhatsApp) | No | Split across apps | Yes |
| **Notion AI / ChatGPT Plus** | No (`$10–$20/mo`, cloud) | Partial (cloud) | Heavy browser/Electron |
| **Obsidian** | Plugins required *(assumption)* | Plugins required *(assumption)* | Yes |
| **Study Ledger** | **Yes (`qwen3:1.7b`, `$0`)** | **Yes (local VAPID worker)** | **Yes (SQLite + Django)** |

> *(2:25–2:40 · 15s)* Compared to what students use today: Notion AI and ChatGPT require cloud connectivity and subscriptions, the free 4-app pile fragments notes from reminders, and Obsidian requires wiring up third-party plugins for local AI and push notifications. Study Ledger unifies all three locally out of the box.

## Team
**Built collaboratively by three students who live this exact low-Wi-Fi, budget-laptop workflow every semester.**

- **Habib Rahat, Belal Salem, and Phat Duong** — built the full-stack Study Ledger application together end to end (Django/SQLite app, local Ollama integration, Web Push reminder worker, and delivery diagnostics)

> *(2:40–2:50 · 10s)* Study Ledger was built collaboratively end to end by Habib Rahat, Belal Salem, and Phat Duong—three students who built the local-first tool we wished we had on campus Wi-Fi and 8 GB laptops.

## Ask
**Judge Study Ledger on its local-first architecture today—then watch our live demo right after this pitch.**

- **Right after these 3 minutes:** Live demo (capture note -> timezone-aware reminder -> offline `qwen3:1.7b` chat -> graceful fallback) + Q&A
- **By 2026-12-16:** Complete 5-student Windows trial, publish 8 GB RAM benchmark, and decide wedge based on Day-5 retention

> *(2:50–3:00 · 10s)* Thank you. Now that our three minutes are up, we'd love to jump straight into a live demo of capturing a lecture note, scheduling a local Web Push reminder, and running `qwen3:1.7b` completely offline—and answer your questions.
