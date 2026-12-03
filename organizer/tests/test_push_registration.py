import json

from django.test import Client, TestCase
from django.urls import reverse

from organizer.models import PushSubscription


class PushRegistrationTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        response = self.client.get(reverse("organizer:notification-settings"))
        self.csrf = self.client.cookies["csrftoken"].value
        self.assertEqual(response.status_code, 200)

    def test_settings_explain_unavailable_delivery_fallback(self):
        response = self.client.get(reverse("organizer:notification-settings"))
        self.assertContains(response, "Background delivery requires an awake computer")
        self.assertContains(response, "Reminders remain in your inbox if delivery is unavailable.")

    def payload(self, enabled=True):
        return {
            "endpoint": "https://push.example.test/device-key",
            "p256dh": "secret-public-key",
            "auth": "secret-auth-key",
            "user_agent": "Supported browser",
            "enabled": enabled,
        }

    def post_payload(self, data, csrf=True):
        headers = {"HTTP_X_CSRFTOKEN": self.csrf} if csrf else {}
        return self.client.post(
            reverse("organizer:push-subscription"),
            data=json.dumps(data),
            content_type="application/json",
            **headers,
        )

    def test_registration_requires_csrf_and_never_returns_subscription_secrets(self):
        self.assertEqual(self.post_payload(self.payload(), csrf=False).status_code, 403)
        response = self.post_payload(self.payload())
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "secret-public-key")
        self.assertNotContains(response, "secret-auth-key")
        self.assertEqual(PushSubscription.objects.count(), 1)

    def test_invalid_enabled_subscription_does_not_create_a_partial_record(self):
        response = self.post_payload({**self.payload(), "p256dh": ""})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(PushSubscription.objects.exists())

    def test_disable_removes_current_browser_subscription(self):
        self.post_payload(self.payload())
        response = self.post_payload(self.payload(enabled=False))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(PushSubscription.objects.exists())
