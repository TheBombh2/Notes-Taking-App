const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "..", "static", "organizer", "service-worker.js"),
  "utf8",
);

function loadWorker() {
  const listeners = {};
  const notifications = [];
  const opened = [];
  const self = {
    addEventListener(name, handler) {
      listeners[name] = handler;
    },
    location: { origin: "https://notes.example.test" },
    registration: {
      showNotification(title, options) {
        notifications.push({ title, options });
        return Promise.resolve();
      },
    },
    clients: {
      matchAll: async () => [],
      openWindow: async (url) => {
        opened.push(url);
      },
    },
  };
  vm.runInNewContext(source, { self, URL, Date, Promise });
  return { listeners, notifications, opened };
}

test("push notifications expire and retries reuse the schedule tag", async () => {
  const worker = loadWorker();
  const event = {
    data: {
      json: () => ({
        title: "Appointment reminder",
        body: "Clinic visit",
        url: "/items/1/edit/",
        schedule_id: 7,
        expires_at: (Date.now() + 60_000) / 1000,
      }),
    },
    waitUntil(promise) {
      this.promise = promise;
    },
  };

  worker.listeners.push(event);
  await event.promise;
  assert.equal(worker.notifications.length, 1);
  assert.equal(worker.notifications[0].options.tag, "reminder-7");
  assert.equal(worker.notifications[0].options.renotify, false);

  const retry = {
    ...event,
    waitUntil(promise) {
      this.promise = promise;
    },
  };
  worker.listeners.push(retry);
  await retry.promise;
  assert.equal(worker.notifications[1].options.tag, "reminder-7");

  const stale = {
    ...event,
    data: { json: () => ({ expires_at: (Date.now() - 1_000) / 1000 }) },
    waitUntil() {
      assert.fail("Expired pushes must not schedule a notification.");
    },
  };
  worker.listeners.push(stale);
  assert.equal(worker.notifications.length, 2);
});

test("click opens an unexpired reminder and ignores an expired one", async () => {
  const worker = loadWorker();
  const click = {
    notification: {
      close() {},
      data: {
        url: "/items/1/edit/",
        expires_at: Date.now() + 60_000,
      },
    },
    waitUntil(promise) {
      this.promise = promise;
    },
  };

  worker.listeners.notificationclick(click);
  await click.promise;
  assert.deepEqual(worker.opened, ["https://notes.example.test/items/1/edit/"]);

  const stale = {
    ...click,
    notification: {
      close() {},
      data: { url: "/items/1/edit/", expires_at: Date.now() - 1_000 },
    },
    waitUntil() {
      assert.fail("Expired clicks must not open a reminder.");
    },
  };
  worker.listeners.notificationclick(stale);
  assert.equal(worker.opened.length, 1);
});
