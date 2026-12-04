const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = fs.readFileSync(
  path.join(__dirname, "..", "static", "organizer", "app.js"),
  "utf8",
);

function initializePage(initialCookie, deviceZone) {
  let cookie = initialCookie;
  let reloads = 0;
  let ready;
  const document = {
    addEventListener(name, callback) {
      if (name === "DOMContentLoaded") ready = callback;
    },
    get cookie() {
      return cookie;
    },
    set cookie(value) {
      cookie = value.split(";")[0];
    },
    querySelector() {
      return null;
    },
    querySelectorAll() {
      return [];
    },
  };
  const window = {
    location: {
      pathname: "/",
      reload() {
        reloads += 1;
      },
    },
  };
  const Intl = {
    DateTimeFormat() {
      return { resolvedOptions: () => ({ timeZone: deviceZone }) };
    },
  };

  vm.runInNewContext(source, { document, window, Intl });
  ready();
  return { cookie, reloads };
}

test("Today refreshes grouping when the device timezone cookie is stale", () => {
  const page = initializePage(
    "device_timezone=America%2FNew_York",
    "Europe/Paris",
  );

  assert.equal(page.cookie, "device_timezone=Europe%2FParis");
  assert.equal(page.reloads, 1);
});

test("Today does not reload when the device timezone cookie already matches", () => {
  const page = initializePage(
    "device_timezone=Europe%2FParis",
    "Europe/Paris",
  );

  assert.equal(page.reloads, 0);
});

test("push subscription waits for the service worker to become active", async () => {
  const listeners = {};
  const controls = {
    "enable-notifications": {
      addEventListener(name, handler) {
        listeners[name] = handler;
      },
    },
    "disable-notifications": { addEventListener() {} },
  };
  const status = { textContent: "" };
  const error = { textContent: "" };
  const publicKey = { textContent: '"AQID"' };
  const actions = { dataset: { renewRequired: "false" } };
  let workerReady = false;
  let subscriptionOptions;
  let request;
  const registration = {
    pushManager: {
      async getSubscription() {
        assert.equal(workerReady, true);
        return null;
      },
      async subscribe(options) {
        assert.equal(workerReady, true);
        subscriptionOptions = options;
        return {
          toJSON: () => ({
            endpoint: "https://push.example.test/device",
            keys: { p256dh: "public-key", auth: "auth-key" },
          }),
        };
      },
    },
  };
  const ready = new Promise((resolve) => {
    setTimeout(() => {
      workerReady = true;
      resolve(registration);
    }, 10);
  });
  const document = {
    addEventListener() {},
    getElementById(id) {
      return controls[id] || (id === "notification-status" ? status :
        id === "notification-error" ? error : id === "vapid-public-key" ? publicKey : null);
    },
    querySelector(selector) {
      if (selector === 'input[name="csrfmiddlewaretoken"]') return { value: "csrf" };
      if (selector === "[data-renew-required]") return actions;
      return null;
    },
  };
  const navigator = {
    serviceWorker: {
      async register() {
        return registration;
      },
      ready,
    },
  };
  const window = { PushManager: {}, Notification: {} };
  const context = {
    document,
    navigator,
    window,
    Notification: { requestPermission: async () => "granted" },
    Uint8Array,
    atob: (value) => Buffer.from(value, "base64").toString("binary"),
    Buffer,
    JSON,
    Promise,
    fetch: async (url, options) => {
      request = { url, options };
      return { ok: true };
    },
  };

  vm.runInNewContext(source, context);
  context.window.setupPushNotifications();
  await listeners.click();

  assert.equal(error.textContent, "");
  assert.equal(status.textContent, "Notifications are enabled for this browser.");
  assert.equal(subscriptionOptions.userVisibleOnly, true);
  assert.equal(subscriptionOptions.applicationServerKey.length, 3);
  assert.equal(request.url, "/api/push-subscriptions/");
  assert.equal(JSON.parse(request.options.body).endpoint, "https://push.example.test/device");
});
