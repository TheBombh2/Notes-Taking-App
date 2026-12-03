import json
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from pywebpush import WebPushException, webpush
from requests.exceptions import RequestException


class PermanentPushError(Exception):
    pass


class ExpiredSubscription(PermanentPushError):
    pass


class TransientPushError(Exception):
    pass


def send_push(subscription, schedule, timeout=5):
    if not settings.VAPID_PUBLIC_KEY or not settings.VAPID_PRIVATE_KEY:
        raise PermanentPushError("Web Push VAPID keys are not configured.")
    expires_at = schedule.send_at + timedelta(seconds=60)
    payload = {
        "title": "Appointment reminder",
        "body": schedule.entry.body,
        "url": f"/items/{schedule.entry_id}/edit/",
        "schedule_id": schedule.pk,
        "expires_at": expires_at.timestamp(),
    }
    subscription_info = {
        "endpoint": subscription.endpoint,
        "keys": {"p256dh": subscription.p256dh, "auth": subscription.auth},
    }
    try:
        webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": settings.VAPID_CLAIMS_EMAIL},
            ttl=60,
            timeout=timeout,
        )
    except WebPushException as error:
        response = getattr(error, "response", None)
        status = getattr(response, "status_code", None)
        if status in (404, 410):
            raise ExpiredSubscription("Push subscription expired.") from error
        if status in (400, 401, 403):
            raise PermanentPushError("Push provider rejected the request.") from error
        raise TransientPushError("Temporary push provider error.") from error
    except (TimeoutError, OSError, RequestException) as error:
        raise TransientPushError("Temporary network error.") from error
    return timezone.now()
