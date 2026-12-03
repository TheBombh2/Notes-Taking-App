self.addEventListener("push", function (event) {
  if (!event.data) return;
  let payload;
  try {
    payload = event.data.json();
  } catch (error) {
    return;
  }
  const expiresAt = Number(payload.expires_at || 0) * 1000;
  if (!expiresAt || Date.now() > expiresAt) return;
  event.waitUntil(self.registration.showNotification(payload.title || "Reminder", {
    body: payload.body || "An appointment is coming up.",
    tag: "reminder-" + payload.schedule_id,
    renotify: false,
    data: { url: payload.url || "/", expires_at: expiresAt }
  }));
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  const data = event.notification.data || {};
  if (!data.expires_at || Date.now() > data.expires_at) return;
  const target = new URL(data.url || "/", self.location.origin).href;
  event.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (clients) {
    for (const client of clients) {
      if (client.url === target && "focus" in client) return client.focus();
    }
    if (self.clients.openWindow) return self.clients.openWindow(target);
  }));
});
