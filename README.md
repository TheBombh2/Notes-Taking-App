# Notes & Todos — Student Notes and Appointment Reminders

**Team Members:** Habib Rahat, Belal Salem, Phat Duong

A single-user local **Django + SQLite** web application for capturing notes, tasks, and appointment reminders with deterministic pre-save classification, tags and mixed-type lists, a local AI chatbot powered by Ollama (`qwen3:1.7b`), and optional local Web Push notifications. No login or cloud API keys are required.

> **Repository Layout Note:** Following standard Django project conventions, the application source code and automated tests live in **`organizer/`** (with project configuration in `config/` and the entry point in `manage.py`) rather than a top-level `src/` or `tests/` directory.

---

## 1. Quick Start (Run the Web App + Local AI Chatbot)

**Prerequisites:** Python 3.12+ (matching Django 6.1; `uv` also supported), Git, and [Ollama](https://ollama.com/).

### Step 1.1 — Clone, install, and initialize the database

```powershell
# 1. Clone the repository and enter the project folder
git clone https://github.com/TheBombh2/Notes-Taking-App.git
cd Notes-Taking-App

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Windows PowerShell
# source .venv/bin/activate           # macOS / Linux

# 3. Install dependencies
python -m pip install -r requirements.txt

# 4. Initialize the local SQLite database and verify setup
python manage.py migrate
python manage.py check
```

### Step 1.2 — Set up the local AI chatbot (Ollama)

The **Chat** page (`/chat/`) runs entirely on your local machine via Ollama; prompts are never sent to a cloud AI service.

```powershell
# 1. Install Ollama (Windows) — or download from https://ollama.com/download
winget install --id Ollama.Ollama --exact

# 2. Open a new terminal and pull the model used by the app
ollama pull qwen3:1.7b
ollama list

# 3. Start Ollama (if not already running in the background)
ollama serve
```

### Step 1.3 — Start the web app

```powershell
python manage.py runserver
```

Open **`http://127.0.0.1:8000/`** in your browser.
- Add notes, tasks, or reminders from Quick Capture (the suggested type is preselected and can be changed before saving).
- View **Today/Upcoming** (`/`), **Inbox** (`/inbox/`), **Lists** (`/lists/`), and **Chat** (`/chat/`).
- Click any item to edit due dates, appointment reminder times (stored timezone-aware in your browser's local timezone), tags, or list membership.
- Saved entries persist automatically in `db.sqlite3` and reload on every restart.
- The first Chat request may take a few seconds while `qwen3:1.7b` loads. If Ollama is stopped or unavailable, Chat reports that state and the rest of the app remains usable.

---

## 2. Running Automated Tests

With `.venv` activated:

```powershell
# Django test suite (141 tests)
python manage.py test

# Frontend & Service Worker tests (requires Node.js 20+)
node --test organizer/tests/app.test.cjs organizer/tests/service_worker.test.cjs
```

---

## 3. Optional — Browser Push Reminders (Web Push + Local Worker)

In-app reminders work out of the box. To also receive **background browser notifications** on Windows 11 (desktop Chrome, Edge, or Firefox):

### Step 3.1 — Generate VAPID keys & set environment variables

Keep the private key outside the repository and never commit it. With `.venv` activated:

```powershell
$keyDirectory = Join-Path $env:LOCALAPPDATA "NotesTakingApp"
New-Item -ItemType Directory -Force -Path $keyDirectory | Out-Null
Push-Location $keyDirectory
try { vapid --gen --applicationServerKey } finally { Pop-Location }

# Set user environment variables (replace with the printed key and your email)
[Environment]::SetEnvironmentVariable("VAPID_PUBLIC_KEY", "<Application Server Key output>", "User")
[Environment]::SetEnvironmentVariable("VAPID_PRIVATE_KEY", (Join-Path $keyDirectory "private_key.pem"), "User")
[Environment]::SetEnvironmentVariable("VAPID_CLAIMS_EMAIL", "mailto:you@example.com", "User")
```

Open a **new PowerShell session** (so the new environment variables load) and start Django (`python manage.py runserver`).

### Step 3.2 — Start the local reminder worker

In a **second PowerShell session** (with `.venv` activated):

```powershell
# Run continuously (polls every 10s; uses a Windows named mutex to prevent duplicates)
python manage.py send_due_reminders

# Or run a single diagnostic scan
python manage.py send_due_reminders --once
```

<details>
<summary>Optional: Auto-start the worker at logon with Windows Task Scheduler</summary>

1. Create a task triggered **At log on** for your Windows account.
2. Action: start `<repo-path>\.venv\Scripts\python.exe` with arguments `manage.py send_due_reminders` and **Start in** set to the repository directory.
3. Under **Settings**, enable restart on failure (e.g., every 1 minute, up to 3 attempts) and set **If the task is already running** to **Do not start a new instance**.
4. Run under the same account/environment that can read `db.sqlite3` and the VAPID environment variables.

</details>

### Step 3.3 — Enable & verify in the browser

1. Open `http://127.0.0.1:8000/`, go to **Notifications**, and click **Enable notifications** (allow browser and Windows notification prompts).
2. Capture a reminder, edit it to set an appointment ~6 minutes ahead with a 5-minute lead (due in ~1 minute).
3. Keep the computer awake and move the tab to the background. When the notification appears, click it to open the reminder.
4. *(Optional)* Inspect provider-acceptance timestamps and within-60-second delivery rate:

```powershell
python manage.py shell -c "from organizer.models import ReminderSchedule as S; rows=S.objects.filter(eligible_at_dispatch=True, accepted_at__isnull=False).only('send_at','accepted_at'); within=sum(r.accepted_at <= r.send_at + __import__('datetime').timedelta(seconds=60) for r in rows); total=S.objects.filter(eligible_at_dispatch=True).count(); print(f'{within}/{total} accepted within 60 seconds ({within / total * 100 if total else 0:.2f}%)')"
```

> **Note:** `accepted_at` records Web Push provider acceptance, not proof of OS display. Unsupported browsers, denied permission, missing VAPID keys, expired subscriptions, sleep/offline host, or a stopped worker leave reminders visible in-app (marked `missed` when overdue).

---

## 4. Project Documentation

- [`docs/backlog.md`](docs/backlog.md) — Rated, ranked backlog and final status
- [`docs/architecture.md`](docs/architecture.md) — Technology choices and component diagram
- [`docs/stories.md`](docs/stories.md) — MVP & AI stories, acceptance criteria, and ownership
- [`docs/testing.md`](docs/testing.md) — Automated test results, acceptance checklist, and known limitations
- [`docs/retro.md`](docs/retro.md) — Retrospective and next-version plan
- [`docs/decisions.md`](docs/decisions.md) — Team decision log and ADRs (`docs/decisions/`)
- [`docs/ai-reflection.md`](docs/ai-reflection.md) — Individual AI reflections

---

## 5. Data & Privacy

SQLite data is stored locally in `db.sqlite3` (gitignored; back it up while the worker is stopped). Push subscription endpoints and key material are stored locally, never displayed in the UI, and registration is CSRF-protected. Do not expose this development server to the network.
