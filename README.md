# Team Members

Habib Rahat
Belal Salem
Phat Duong

# Local notes and appointment reminders

This is a single-user Django and SQLite application. Captures are saved before appointment details are requested. Reminder times are entered in the browser's local timezone and stored as timezone-aware instants; notification delivery requires the local worker and a browser subscription.

## Local setup (Windows PowerShell)

Use Python 3.15 or another Python version supported by the selected Django release.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Capture a thought, then edit a suggested Reminder to enter its appointment and lead (5 minutes through 30 days). Django's timezone setting defaults to UTC; the browser supplies its IANA timezone when saving appointment inputs.

## Local chatbot setup

The Chat page uses Ollama on this computer only; prompts are not sent to a cloud AI service. Install Ollama for Windows, open a new PowerShell session, then download the model used by the app:

```powershell
winget install --id Ollama.Ollama --exact
ollama pull qwen3:1.7b
ollama list
```

Keep Ollama running while using Chat. If it is not already running, start it with `ollama serve`. Then start Django with `python manage.py runserver` and open **Chat** from the app navigation. The first request may take longer while the model loads. If the local runtime or model is unavailable, Chat reports that state and the rest of the app remains usable.

## Web Push prerequisites

Web Push needs a VAPID public/private key pair and a claim email. Keep the private key local and private; never commit it. Set these environment variables in the same Windows account/session that starts both Django and the worker:

Generate the key pair from a directory outside the repository. The command writes `private_key.pem` and `public_key.pem` into the current directory; `--applicationServerKey` prints the public key for the browser:

```powershell
$keyDirectory = Join-Path $env:LOCALAPPDATA "NotesTakingApp"
New-Item -ItemType Directory -Force -Path $keyDirectory | Out-Null
Push-Location $keyDirectory
try { & "C:\path\to\Notes Taking App\.venv\Scripts\vapid.exe" --gen --applicationServerKey } finally { Pop-Location }

[Environment]::SetEnvironmentVariable("VAPID_PUBLIC_KEY", "<Application Server Key output>", "User")
[Environment]::SetEnvironmentVariable("VAPID_PRIVATE_KEY", (Join-Path $keyDirectory "private_key.pem"), "User")
[Environment]::SetEnvironmentVariable("VAPID_CLAIMS_EMAIL", "mailto:you@example.com", "User")
```

Use a contact email you control for the VAPID claim. Start Django and the Task Scheduler worker from a new PowerShell session after setting these values. Open **Notifications** and choose **Enable notifications**; permission is requested only after this action. The supported acceptance matrix is current stable desktop Chrome, Edge, or Firefox on Windows 11 with the application tab in the background. Browser and OS notification settings must permit notifications. Unsupported browsers, denied permission, absent VAPID configuration, expired subscriptions, sleep/offline host, or a stopped worker leave reminders visible in-app; no timely delivery is promised in those states.

## Windows Task Scheduler worker

Create one task in Task Scheduler:

1. Trigger: **At log on** for the student account.
2. Action: start `C:\path\to\Notes Taking App\.venv\Scripts\python.exe`.
3. Arguments: `manage.py send_due_reminders`.
4. Start in: the project directory.
5. In **Settings**, enable restart on failure (for example, every 1 minute, up to 3 attempts) and set **If the task is already running** to **Do not start a new instance**.
6. Run under the same account and environment that can read the database and VAPID keys. Keep the host awake for punctual delivery.

The command itself also acquires a Windows named mutex, polls every 10 seconds, claims rows transactionally, and exits rather than starting a duplicate worker. For a one-scan diagnostic, run `python manage.py send_due_reminders --once`.

## Manual browser acceptance

1. Run Django and one `send_due_reminders` worker, then open `http://127.0.0.1:8000/` in desktop Chrome, Edge, or Firefox on Windows 11.
2. Open **Notifications** and choose **Enable notifications**. Allow the browser and Windows notification permission prompts.
3. Capture a reminder, open its edit page, set its appointment about 6 minutes ahead, and choose a 5-minute lead. The notification should be due in about 1 minute.
4. Leave the computer awake and online, move the app tab to the background, and wait. Confirm a Windows/browser notification appears; click it and verify it opens the reminder.
5. Inspect the reminder in the Inbox. To see provider-acceptance timestamps, run:

   ```powershell
   python manage.py shell -c "from organizer.models import ReminderSchedule; print(*ReminderSchedule.objects.order_by('-id').values('state','send_at','accepted_at')[:5], sep='\n')"
   ```

`accepted_at` records provider acceptance, not proof that Windows displayed the notification. If notification delivery is unavailable, the reminder remains available in-app.

## Delivery evidence and 99% target

Provider acceptance—not OS/browser display—is the measurable delivery event. The database records each schedule's calculated `send_at`, `accepted_at`, attempt count, final state, and whether an enabled subscription was present at dispatch. For schedules meeting the external prerequisites (supported browser/OS, awake host, running worker, working network, granted permission, and valid subscription), calculate the within-60-second provider-acceptance rate over a representative operating period. From PowerShell:

```powershell
python manage.py shell -c "from organizer.models import ReminderSchedule as S; rows=S.objects.filter(eligible_at_dispatch=True, accepted_at__isnull=False).only('send_at','accepted_at'); within=sum(r.accepted_at <= r.send_at + __import__('datetime').timedelta(seconds=60) for r in rows); total=S.objects.filter(eligible_at_dispatch=True).count(); print(f'{within}/{total} accepted within 60 seconds ({within / total * 100 if total else 0:.2f}%)')"
```

The database cannot prove that the PC was awake, the browser was supported, or OS display was enabled. Record those prerequisites alongside a measurement; do not interpret provider acceptance as confirmation that a notification was displayed.

## Data and privacy

SQLite data is stored in `db.sqlite3` in the project directory. Back it up while the worker is stopped. Push subscription endpoints and key material are stored locally, never shown in the UI, and the registration endpoint is CSRF-protected. Do not expose this development server to the network.
