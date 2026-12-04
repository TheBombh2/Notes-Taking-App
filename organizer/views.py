import json
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote

from django.conf import settings
from django.contrib import messages
from django.db import DatabaseError, transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from organizer.forms import EntryEditForm, PushSubscriptionForm, QuickCaptureForm
from organizer.models import Entry, PushSubscription, ReminderSchedule
from organizer.queries import inbox_entries, today_entries, upcoming_entries
from organizer.services.reminders import reconcile_schedule


def _refresh_overdue():
    cutoff = timezone.now() - timedelta(seconds=60)
    ReminderSchedule.objects.filter(
        state__in=[ReminderSchedule.State.PENDING, ReminderSchedule.State.SENDING],
        send_at__lte=cutoff,
    ).update(
        state=ReminderSchedule.State.MISSED,
        claimed_at=None,
        last_error="Reminder window elapsed before dispatch.",
        next_attempt_at=None,
    )


def today(request):
    _refresh_overdue()
    timezone_name = unquote(request.COOKIES.get("device_timezone", "UTC"))
    return render(
        request,
        "organizer/today.html",
        {
            "capture_form": QuickCaptureForm(),
            "today_entries": today_entries(timezone_name=timezone_name),
            "upcoming_entries": upcoming_entries(timezone_name=timezone_name),
        },
    )


def inbox(request):
    _refresh_overdue()
    return render(
        request,
        "organizer/inbox.html",
        {
            "capture_form": QuickCaptureForm(
                initial={"kind": Entry.Kind.NOTE}
            ),
            "entries": inbox_entries(),
        },
    )


@require_POST
def capture(request):
    form = QuickCaptureForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            "organizer/inbox.html",
            {"capture_form": form, "entries": inbox_entries()},
            status=400,
        )
    try:
        with transaction.atomic():
            entry = Entry.objects.create(
                body=form.cleaned_data["body"],
                kind=form.cleaned_data["kind"],
            )
    except DatabaseError:
        form.add_error(
            None,
            "We couldn't save this item. Your text and selected type are still here; please try again.",
        )
        return render(
            request,
            "organizer/inbox.html",
            {"capture_form": form, "entries": inbox_entries()},
            status=503,
        )
    messages.success(request, f"Captured as {entry.get_kind_display()}.")
    return redirect("organizer:inbox")


@require_http_methods(["GET", "POST"])
def edit_entry(request, pk):
    entry = get_object_or_404(Entry.objects.select_related("reminder_schedule"), pk=pk)
    if request.method == "POST":
        form = EntryEditForm(request.POST, instance=entry)
        if form.is_valid():
            with transaction.atomic():
                entry = form.save(commit=False)
                entry.due_at = form.cleaned_data.get("due_at")
                entry.save()
                if entry.kind == Entry.Kind.REMINDER:
                    reconcile_schedule(
                        entry,
                        form.cleaned_data["appointment_at"],
                        form.cleaned_data["lead_minutes"] * 60,
                    )
                else:
                    reconcile_schedule(entry)
            messages.success(request, "Item details saved.")
            return redirect("organizer:inbox")
    else:
        form = EntryEditForm(instance=entry)
    schedule = getattr(entry, "reminder_schedule", None)
    appointment_utc = (
        schedule.appointment_at.isoformat()
        if schedule and request.method == "GET"
        else ""
    )
    return render(
        request,
        "organizer/item_edit.html",
        {"form": form, "entry": entry, "appointment_utc": appointment_utc},
    )


@require_POST
def delete_entry(request, pk):
    entry = get_object_or_404(Entry, pk=pk)
    entry.delete()
    messages.success(request, "Item deleted.")
    return redirect("organizer:inbox")


@require_POST
def complete_task(request, pk):
    entry = get_object_or_404(Entry, pk=pk)
    if entry.kind == Entry.Kind.TASK and entry.completed_at is None:
        entry.completed_at = timezone.now()
        entry.save(update_fields=["completed_at", "updated_at"])
        messages.success(request, "Task completed.")
    return redirect("organizer:today")


def notification_settings(request):
    enabled_count = PushSubscription.objects.filter(enabled=True).count()
    return render(
        request,
        "organizer/notification_settings.html",
        {
            "enabled_count": enabled_count,
            "disabled_count": PushSubscription.objects.filter(enabled=False).count(),
            "vapid_public_key": settings.VAPID_PUBLIC_KEY,
        },
    )


@require_POST
def register_subscription(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse({"error": "Invalid JSON."}, status=400)
    form = PushSubscriptionForm(data)
    if not form.is_valid():
        return JsonResponse({"error": "Invalid subscription data."}, status=400)
    values = form.cleaned_data
    subscription, _ = PushSubscription.objects.get_or_create(
        endpoint=values["endpoint"],
        defaults={
            "p256dh": values["p256dh"],
            "auth": values["auth"],
            "user_agent": values["user_agent"],
            "enabled": values["enabled"],
        },
    )
    if not values["enabled"]:
        subscription.delete()
    else:
        subscription.p256dh = values["p256dh"]
        subscription.auth = values["auth"]
        subscription.user_agent = values["user_agent"]
        subscription.enabled = True
        subscription.disabled_at = None
        subscription.save(
            update_fields=[
                "p256dh",
                "auth",
                "user_agent",
                "enabled",
                "disabled_at",
            ]
        )
        PushSubscription.objects.filter(enabled=False).exclude(
            pk=subscription.pk
        ).delete()
    return JsonResponse({"enabled": subscription.enabled})


def service_worker(request):
    path = Path(__file__).parent / "static" / "organizer" / "service-worker.js"
    if not path.is_file():
        raise Http404
    response = FileResponse(path.open("rb"), content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    response["Cache-Control"] = "no-cache"
    return response
