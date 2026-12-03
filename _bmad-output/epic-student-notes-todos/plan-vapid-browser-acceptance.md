---
title: 'Configure VAPID and verify browser reminders'
type: chore
ticket: ''
created: '2026-12-03'
status: built
baseline_revision: 'c3b5de31a13b64636055a43edacb02370bde31f2'
route: oneshot
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: []
review_loop_iteration: 0
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Live Web Push delivery and browser acceptance remain unverified because VAPID is not configured.

**Approach:** Configure a local VAPID key pair without exposing the private key, run the available checks and browser delivery attempt, then document how to manually enable, trigger, and observe reminders and their delivery evidence.

</frozen-after-approval>

## Implementation Notes

The installed VAPID CLI writes keys into its working directory and `--json` does not generate a key JSON file; generated keys were moved to protected per-user storage, and the README now directs generation outside the repository. Browser acceptance exposed a subscription race when PushManager ran before the service worker was active; the client now waits for `navigator.serviceWorker.ready`, with a regression test. The integrated browser is VS Code Electron/Chromium, so it is useful for exercising the flow but is not one of the supported Chrome/Edge/Firefox acceptance configurations.

Firefox created an enabled push subscription, and the one approved test reminder completed with provider state `accepted`, one attempt, and no recorded error. The app tab was in the background during dispatch. The user subsequently reported completing the manual browser test.

The direct quick review found no issues. Final verification passed: 34 organizer tests, Django system checks, and all 3 Node tests.

## Verification

**Commands:**
- `python manage.py test organizer` -- expected: all organizer tests pass.
- `python manage.py check` -- expected: no Django configuration or model errors.
- `node --test organizer/tests/service_worker.test.cjs organizer/tests/app.test.cjs` -- expected: service-worker and client push setup tests pass.
- Browser acceptance -- expected: a supported browser receives and opens a timely background reminder with the documented prerequisites.
