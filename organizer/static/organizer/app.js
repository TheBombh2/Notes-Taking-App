(function () {
  function localDateTimeValue(date) {
    function pad(value) { return String(value).padStart(2, "0"); }
    return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" +
      pad(date.getDate()) + "T" + pad(date.getHours()) + ":" + pad(date.getMinutes());
  }

  document.addEventListener("DOMContentLoaded", function () {
    const deviceZone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
    const timezoneCookie = document.cookie.split("; ").find(function (cookie) {
      return cookie.startsWith("device_timezone=");
    });
    const timezoneCookieMatches = timezoneCookie ===
      "device_timezone=" + encodeURIComponent(deviceZone);
    document.cookie = "device_timezone=" + encodeURIComponent(deviceZone) + "; path=/; SameSite=Lax";
    if (!timezoneCookieMatches && window.location.pathname === "/") {
      window.location.reload();
      return;
    }
    const form = document.querySelector("[data-appointment-utc]");
    if (form) {
      const zone = form.querySelector('[name="timezone_name"]');
      const dateField = form.querySelector('[name="appointment_local"]');
      const dueField = form.querySelector('[name="due_local"]');
      if (zone && !zone.value) zone.value = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
      if (dateField && form.dataset.appointmentUtc && !dateField.value) {
        dateField.value = localDateTimeValue(new Date(form.dataset.appointmentUtc));
      }
      if (dueField && form.dataset.dueUtc && !dueField.value) {
        dueField.value = localDateTimeValue(new Date(form.dataset.dueUtc));
      }
      const kind = form.querySelector('[name="kind"]');
      const timing = form.querySelector("[data-reminder-fields]");
      const taskTiming = form.querySelector("[data-task-fields]");
      function updateTimingVisibility() {
        if (timing && kind) timing.hidden = kind.value !== "reminder";
        if (taskTiming && kind) taskTiming.hidden = kind.value !== "task";
      }
      if (kind) {
        kind.addEventListener("change", updateTimingVisibility);
        updateTimingVisibility();
      }
    }

    document.querySelectorAll("[data-local-time]").forEach(function (element) {
      const date = new Date(element.dataset.localTime);
      if (!Number.isNaN(date.getTime())) {
        element.textContent = new Intl.DateTimeFormat(undefined, {
          dateStyle: "medium", timeStyle: "short"
        }).format(date);
      }
    });
  });

  window.setupPushNotifications = function () {
    const enable = document.getElementById("enable-notifications");
    const disable = document.getElementById("disable-notifications");
    const status = document.getElementById("notification-status");
    const error = document.getElementById("notification-error");
    const publicKeyNode = document.getElementById("vapid-public-key");
    const actions = document.querySelector("[data-renew-required]");
    if (!enable || !status) return;
    const csrf = document.querySelector('input[name="csrfmiddlewaretoken"]').value;
    const api = "/api/push-subscriptions/";

    function reportError(message) { error.textContent = message; }
    function decodeKey(encoded) {
      const padding = "=".repeat((4 - encoded.length % 4) % 4);
      const raw = atob((encoded + padding).replace(/-/g, "+").replace(/_/g, "/"));
      return Uint8Array.from(raw, function (character) { return character.charCodeAt(0); });
    }
    async function saveSubscription(subscription, enabled) {
      const json = subscription.toJSON();
      const response = await fetch(api, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf },
        body: JSON.stringify({
          endpoint: json.endpoint,
          p256dh: json.keys && json.keys.p256dh || "",
          auth: json.keys && json.keys.auth || "",
          user_agent: navigator.userAgent,
          enabled: enabled
        })
      });
      if (!response.ok) throw new Error("Could not save notification settings.");
    }
    enable.addEventListener("click", async function () {
      reportError("");
      try {
        if (!("serviceWorker" in navigator) || !("PushManager" in window) || !("Notification" in window)) {
          throw new Error("This browser does not support background notifications. Your reminders remain in the inbox.");
        }
        if (!publicKeyNode || !publicKeyNode.textContent.trim()) {
          throw new Error("Web Push is not configured. Your reminders remain in the inbox.");
        }
        const permission = await Notification.requestPermission();
        if (permission !== "granted") throw new Error("Notifications are not allowed. Enable them in browser settings to try again.");
        const registration = await navigator.serviceWorker.register("/service-worker.js");
        await navigator.serviceWorker.ready;
        let subscription = await registration.pushManager.getSubscription();
        if (subscription && actions && actions.dataset.renewRequired === "true") {
          await subscription.unsubscribe();
          subscription = null;
        }
        if (!subscription) {
          subscription = await registration.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: decodeKey(JSON.parse(publicKeyNode.textContent))
          });
        }
        await saveSubscription(subscription, true);
        status.textContent = "Notifications are enabled for this browser.";
      } catch (exception) {
        reportError(exception.message || "Notifications could not be enabled.");
      }
    });
    disable.addEventListener("click", async function () {
      reportError("");
      try {
        const registration = await navigator.serviceWorker.getRegistration("/");
        const subscription = registration && await registration.pushManager.getSubscription();
        if (subscription) {
          await saveSubscription(subscription, false);
          await subscription.unsubscribe();
        }
        status.textContent = "Notifications are disabled for this browser.";
      } catch (exception) {
        reportError(exception.message || "Notifications could not be disabled.");
      }
    });
  };
})();
