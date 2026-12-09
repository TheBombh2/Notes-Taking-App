import json
from datetime import timedelta
from pathlib import Path
from urllib.parse import unquote

from django.conf import settings
from django.contrib import messages
from django.db import DatabaseError, IntegrityError, transaction
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from organizer.forms import (
    EntryEditForm,
    ListNameForm,
    PushSubscriptionForm,
    QuickCaptureForm,
    TagFilterForm,
)
from organizer.models import (
    ChatAction,
    ChatTurn,
    Entry,
    OrganizerList,
    PushSubscription,
    ReminderSchedule,
    Tag,
)
from organizer.queries import inbox_entries, list_entries, today_entries, upcoming_entries
from organizer.services.reminders import reconcile_schedule
from organizer.services.chat import (
    PENDING_TURN_GRACE_SECONDS,
    REQUEST_TIMEOUT_SECONDS,
    LocalChatAdapter,
    format_action_preview,
    parse_local_wall_time,
    process_chat_turn,
    snapshot_matches,
    target_snapshot,
)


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
    tag_form = TagFilterForm(request.GET if "tags" in request.GET else None)
    selected_tag_ids = (
        tag_form.cleaned_data["tags"].values_list("pk", flat=True)
        if tag_form.is_valid()
        else ()
    )
    return render(
        request,
        "organizer/inbox.html",
        {
            "capture_form": QuickCaptureForm(
                initial={"kind": Entry.Kind.NOTE}
            ),
            "entries": inbox_entries(selected_tag_ids),
            "tag_form": tag_form,
            "filters_active": tag_form.is_valid() and bool(selected_tag_ids),
            "filter_submitted": "tags" in request.GET,
        },
    )


@require_POST
def capture(request):
    form = QuickCaptureForm(request.POST)
    if not form.is_valid():
        return render(
            request,
            "organizer/inbox.html",
            {
                "capture_form": form,
                "entries": inbox_entries(),
                "tag_form": TagFilterForm(),
                "filters_active": False,
                "filter_submitted": False,
            },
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
        try:
            existing_entries = list(inbox_entries())
        except DatabaseError:
            existing_entries = []
        return render(
            request,
            "organizer/inbox.html",
            {
                "capture_form": form,
                "entries": existing_entries,
                "tag_form": TagFilterForm(),
                "filters_active": False,
                "filter_submitted": False,
            },
            status=503,
        )
    messages.success(request, f"Captured as {entry.get_kind_display()}.")
    return redirect("organizer:inbox")


@require_http_methods(["GET", "POST"])
def edit_entry(request, pk):
    entry = get_object_or_404(Entry.objects.select_related("reminder_schedule"), pk=pk)
    original_kind = entry.kind
    original_schedule = getattr(entry, "reminder_schedule", None)
    if request.method == "POST":
        form = EntryEditForm(request.POST, instance=entry)
        if form.is_valid():
            try:
                with transaction.atomic():
                    entry = form.save(commit=False)
                    entry.due_at = form.cleaned_data.get("due_at")
                    entry.organizer_list = form.cleaned_data["organizer_list"]
                    entry.save()
                    form.save_m2m()
                    if entry.kind == Entry.Kind.REMINDER:
                        appointment_at = form.cleaned_data["appointment_at"]
                        lead_seconds = form.cleaned_data["lead_minutes"] * 60
                        schedule_unchanged = (
                            original_kind == Entry.Kind.REMINDER
                            and original_schedule is not None
                            and original_schedule.appointment_at == appointment_at
                            and original_schedule.lead_seconds == lead_seconds
                        )
                        if not schedule_unchanged:
                            reconcile_schedule(entry, appointment_at, lead_seconds)
                    else:
                        reconcile_schedule(entry)
            except DatabaseError:
                entry.refresh_from_db()
                form.add_error(
                    None,
                    "We couldn't save this item. Your changes are still here; please try again.",
                )
                schedule = getattr(entry, "reminder_schedule", None)
                appointment_utc = ""
            else:
                messages.success(request, "Item details saved.")
                return redirect("organizer:inbox")
        else:
            schedule = getattr(entry, "reminder_schedule", None)
            appointment_utc = ""
    else:
        timezone_name = unquote(request.COOKIES.get("device_timezone", "UTC"))
        form = EntryEditForm(
            instance=entry,
            initial={"timezone_name": timezone_name},
        )
        schedule = getattr(entry, "reminder_schedule", None)
        appointment_utc = schedule.appointment_at.isoformat() if schedule else ""
    return render(
        request,
        "organizer/item_edit.html",
        {
            "form": form,
            "entry": entry,
            "appointment_utc": appointment_utc,
            "saved_times": request.method == "GET",
        },
    )


@require_http_methods(["GET", "POST"])
def lists(request):
    if request.method == "POST":
        form = ListNameForm(request.POST)
        if form.is_valid():
            try:
                organizer_list = form.save()
            except DatabaseError:
                form.add_error(
                    None,
                    "We couldn't create this list. Its name is still here; please try again.",
                )
            else:
                messages.success(request, f"Created “{organizer_list.name}”.")
                return redirect("organizer:list-detail", pk=organizer_list.pk)
    else:
        form = ListNameForm()
    return render(
        request,
        "organizer/lists.html",
        {"form": form, "lists": OrganizerList.objects.all()},
    )


def list_detail(request, pk):
    organizer_list = get_object_or_404(OrganizerList, pk=pk)
    return render(
        request,
        "organizer/list_detail.html",
        {"organizer_list": organizer_list, "entries": list_entries(organizer_list)},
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


def _mark_stale_pending_turns():
    cutoff = timezone.now() - timedelta(
        seconds=REQUEST_TIMEOUT_SECONDS + PENDING_TURN_GRACE_SECONDS
    )
    stale = ChatTurn.objects.filter(
        status=ChatTurn.Status.PENDING,
        created_at__lte=cutoff,
    )
    stale.update(
        status=ChatTurn.Status.FAILED,
        failure_code=ChatTurn.FailureCode.INFERENCE_INTERRUPTED,
        completed_at=timezone.now(),
    )


def chat(request):
    _mark_stale_pending_turns()
    adapter = LocalChatAdapter()
    runtime_available = adapter.runtime_available()
    pending_exists = ChatTurn.objects.filter(status=ChatTurn.Status.PENDING).exists()
    return render(
        request,
        "organizer/chat.html",
        {
            "turns": ChatTurn.objects.all(),
            "runtime_available": runtime_available,
            "pending_exists": pending_exists,
        },
    )


@require_POST
def chat_turn(request):
    _mark_stale_pending_turns()
    message = request.POST.get("message", "").strip()
    if not message:
        messages.error(request, "Enter a question before sending.")
        return redirect("organizer:chat")
    if len(message) > 2000:
        messages.error(request, "Keep your question to 2,000 characters or fewer.")
        return redirect("organizer:chat")
    if ChatTurn.objects.filter(status=ChatTurn.Status.PENDING).exists():
        messages.error(request, "A local answer is already in progress.")
        return redirect("organizer:chat")

    try:
        with transaction.atomic():
            turn = ChatTurn.objects.create(user_text=message)
    except IntegrityError:
        messages.error(request, "A local answer is already in progress.")
        return redirect("organizer:chat")
    timezone_name = unquote(request.COOKIES.get("device_timezone", "UTC"))
    process_chat_turn(turn, timezone_name)
    return redirect("organizer:chat")


@require_POST
def clear_chat(request):
    if ChatTurn.objects.filter(status=ChatTurn.Status.PENDING).exists():
        messages.error(request, "Wait for the current answer to finish before clearing history.")
        return redirect("organizer:chat")
    ChatTurn.objects.all().delete()
    messages.success(request, "Chat history cleared. Your saved items were not changed.")
    return redirect("organizer:chat")


@require_POST
def chat_action_select(request, action_id):
    timezone_name = unquote(request.COOKIES.get("device_timezone", "UTC"))
    with transaction.atomic():
        action = get_object_or_404(ChatAction.objects.select_for_update(), pk=action_id)
        if action.status != ChatAction.Status.AWAITING_SELECTION:
            messages.error(request, "This choice is no longer available.")
            return redirect("organizer:chat")
        candidates = action.candidate_entry_ids
        selected_pk = None
        if "candidate_id" in request.POST:
            try:
                candidate_pk = int(request.POST.get("candidate_id", ""))
            except (TypeError, ValueError):
                messages.error(request, "Choose one of the displayed numbered options.")
                return redirect("organizer:chat")
            if candidate_pk not in candidates:
                messages.error(request, "Choose one of the displayed numbered options.")
                return redirect("organizer:chat")
            selected_pk = candidate_pk
        else:
            try:
                option = int(request.POST.get("option", ""))
            except (TypeError, ValueError):
                messages.error(request, "Choose one of the displayed numbered options.")
                return redirect("organizer:chat")
            if option < 1 or option > len(candidates):
                messages.error(request, "Choose one of the displayed numbered options.")
                return redirect("organizer:chat")
            selected_pk = candidates[option - 1]
        try:
            target = Entry.objects.select_for_update().select_related("reminder_schedule").get(pk=selected_pk)
        except Entry.DoesNotExist:
            action.status = ChatAction.Status.FAILED
            action.completed_at = timezone.now()
            action.save(update_fields=["status", "completed_at", "updated_at"])
            messages.error(request, "That target is no longer available. Please request a fresh proposal.")
            return redirect("organizer:chat")

        action.target_entry = target
        payload = action.payload
        action_tz = payload.get("timezone_name") or timezone_name
        if action.action_kind == "complete_task":
            action.target_snapshot = target_snapshot(target)
            if target.kind != Entry.Kind.TASK or target.completed_at is not None:
                action.status = ChatAction.Status.FAILED
                action.completed_at = timezone.now()
                action.save(update_fields=["target_entry", "target_snapshot", "status", "completed_at", "updated_at"])
                messages.error(request, "That task changed or is no longer incomplete.")
            else:
                target.completed_at = timezone.now()
                target.save(update_fields=["completed_at", "updated_at"])
                action.status = ChatAction.Status.APPLIED
                action.completed_at = timezone.now()
                action.save(update_fields=["target_entry", "target_snapshot", "status", "completed_at", "updated_at"])
                messages.success(request, f"Completed task: {target.body}")
        else:
            target_list = None
            if action.action_kind == "assign_list":
                target_list = OrganizerList.objects.filter(
                    name__iexact=payload["list_name"]
                ).first()
            preview = (
                format_action_preview(action.action_kind, payload, target, action_tz)
                if action.action_kind != "assign_list" or target_list is not None
                else None
            )
            if not preview:
                action.status = ChatAction.Status.FAILED
                action.completed_at = timezone.now()
                action.save(update_fields=["status", "completed_at", "updated_at"])
                messages.error(request, "That organization request is invalid or the target changed; no write was made.")
            else:
                action.status = ChatAction.Status.AWAITING_CONFIRMATION
                action.preview = preview
                action.target_list = target_list
                action.target_snapshot = target_snapshot(target, target_list)
                update_fields = ["target_entry", "target_snapshot", "status", "preview", "updated_at"]
                if action.action_kind == "assign_list":
                    update_fields.append("target_list")
                action.save(update_fields=update_fields)
    return redirect("organizer:chat")


@require_POST
def chat_action_confirm(request, action_id):
    action = get_object_or_404(ChatAction, pk=action_id)
    if action.status == ChatAction.Status.APPLIED:
        messages.success(request, "This proposal was already applied.")
        return redirect("organizer:chat")
    if action.status == ChatAction.Status.CANCELLED:
        messages.info(request, "This proposal was already cancelled.")
        return redirect("organizer:chat")
    if action.status != ChatAction.Status.AWAITING_CONFIRMATION:
        messages.error(request, "This proposal is not ready for confirmation.")
        return redirect("organizer:chat")

    timezone_name = unquote(request.COOKIES.get("device_timezone", "UTC"))
    payload = action.payload
    try:
        with transaction.atomic():
            try:
                action = ChatAction.objects.select_for_update().get(pk=action_id)
            except ChatAction.DoesNotExist:
                messages.error(request, "This proposal is no longer available.")
                return redirect("organizer:chat")
            if action.status == ChatAction.Status.APPLIED:
                messages.success(request, "This proposal was already applied.")
                return redirect("organizer:chat")
            if action.status == ChatAction.Status.CANCELLED:
                messages.info(request, "This proposal was already cancelled.")
                return redirect("organizer:chat")
            if action.status != ChatAction.Status.AWAITING_CONFIRMATION:
                messages.error(request, "This proposal is not ready for confirmation.")
                return redirect("organizer:chat")
            payload = action.payload
            action_tz = payload.get("timezone_name") or timezone_name
            if action.action_kind in {"create_task", "create_reminder", "create_note", "create_list"}:
                if action.action_kind == "create_task":
                    due_local = payload.get("due_local")
                    due_at = parse_local_wall_time(due_local, action_tz) if due_local else None
                    if due_local and due_at is None:
                        raise ValueError("Invalid or ambiguous local task time.")
                    entry = Entry.objects.create(body=payload["body"], kind=Entry.Kind.TASK, due_at=due_at)
                elif action.action_kind == "create_reminder":
                    appointment = parse_local_wall_time(payload.get("appointment_local"), action_tz)
                    if appointment is None:
                        raise ValueError("A reminder appointment is required.")
                    lead = payload.get("lead_seconds") or 900
                    entry = Entry.objects.create(body=payload["body"], kind=Entry.Kind.REMINDER)
                    reconcile_schedule(entry, appointment, lead)
                elif action.action_kind == "create_note":
                    Entry.objects.create(body=payload["body"], kind=Entry.Kind.NOTE)
                else:
                    form = ListNameForm({"name": payload["list_name"]})
                    if not form.is_valid():
                        raise ValueError("Invalid or duplicate list name.")
                    form.save()
            else:
                if action.target_entry_id is None:
                    raise ValueError("A target is required.")
                entry = Entry.objects.select_for_update().select_related("reminder_schedule").get(pk=action.target_entry_id)
                target_list = None
                if action.target_list_id is not None:
                    target_list = OrganizerList.objects.select_for_update().filter(
                        pk=action.target_list_id
                    ).first()
                if action.target_snapshot is not None and not snapshot_matches(
                    entry, action.target_snapshot, target_list
                ):
                    action.status = ChatAction.Status.FAILED
                    action.completed_at = timezone.now()
                    action.save(update_fields=["status", "completed_at", "updated_at"])
                    messages.error(request, "That target changed. Nothing was saved; please request a fresh proposal.")
                    return redirect("organizer:chat")
                if action.action_kind == "apply_predefined_tag":
                    tag = Tag.objects.select_for_update().get(
                        slug=payload["tag_slug"],
                        scope=Tag.Scope.PREDEFINED,
                    )
                    entry.tags.add(tag)
                elif action.action_kind == "create_and_apply_course_tag":
                    name = payload["tag_name"].strip()
                    slug = payload["tag_slug"]
                    predefined = Tag.objects.filter(slug=slug, scope=Tag.Scope.PREDEFINED).exists()
                    if predefined:
                        raise ValueError("A predefined tag cannot be reclassified.")
                    tag, _ = Tag.objects.select_for_update().get_or_create(
                        slug=slug,
                        defaults={"name": name, "scope": Tag.Scope.COURSE},
                    )
                    if tag.scope != Tag.Scope.COURSE:
                        raise ValueError("A predefined tag cannot be reclassified.")
                    entry.tags.add(tag)
                elif action.action_kind == "assign_list":
                    if (
                        target_list is None
                        or target_list.name.casefold() != payload["list_name"].casefold()
                    ):
                        raise ValueError("The list no longer exists.")
                    entry.organizer_list = target_list
                    entry.save(update_fields=["organizer_list", "updated_at"])
                elif action.action_kind == "remove_list":
                    requested_list = payload.get("list_name")
                    if entry.organizer_list is None or (
                        requested_list
                        and entry.organizer_list.name.casefold() != requested_list.casefold()
                    ):
                        raise ValueError("The item is not in the specified list.")
                    entry.organizer_list = None
                    entry.save(update_fields=["organizer_list", "updated_at"])
                elif action.action_kind == "delete_entry":
                    entry.delete()
                elif action.action_kind == "cancel_reminder":
                    schedule = getattr(entry, "reminder_schedule", None)
                    if not schedule or schedule.state not in {ReminderSchedule.State.PENDING, ReminderSchedule.State.SENDING}:
                        raise ValueError("That reminder schedule is no longer cancellable.")
                    reconcile_schedule(entry)
                elif action.action_kind == "edit_task":
                    entry.body = payload.get("change_body") or entry.body
                    if payload.get("clear_due"):
                        entry.due_at = None
                    elif payload.get("due_local"):
                        due_at = parse_local_wall_time(payload["due_local"], action_tz)
                        if due_at is None:
                            raise ValueError("Invalid local task time.")
                        entry.due_at = due_at
                    entry.save()
                elif action.action_kind == "edit_reminder":
                    entry.body = payload.get("change_body") or entry.body
                    entry.save()
                    appointment_value = payload.get("appointment_local")
                    lead_value = payload.get("lead_seconds")
                    if appointment_value is not None or lead_value is not None:
                        appointment = parse_local_wall_time(appointment_value, action_tz) if appointment_value else None
                        if appointment_value and appointment is None:
                            raise ValueError("Invalid or ambiguous local appointment time.")
                        schedule = getattr(entry, "reminder_schedule", None)
                        if appointment is None:
                            appointment = schedule.appointment_at if schedule else None
                        if appointment is None:
                            raise ValueError("An appointment date and time is required to set a reminder schedule.")
                        lead = lead_value if lead_value is not None else (schedule.lead_seconds if schedule else 900)
                        reconcile_schedule(entry, appointment, lead)
                else:
                    raise ValueError(f"Unsupported action kind: {action.action_kind}")
            action.status = ChatAction.Status.APPLIED
            action.completed_at = timezone.now()
            action.save(update_fields=["status", "completed_at", "updated_at"])
    except (DatabaseError, IntegrityError, ValueError, Entry.DoesNotExist, Tag.DoesNotExist):
        action.status = ChatAction.Status.FAILED
        action.completed_at = timezone.now()
        action.save(update_fields=["status", "completed_at", "updated_at"])
        messages.error(request, "The change could not be applied. No saved item was changed.")
        return redirect("organizer:chat")
    messages.success(request, "Chat proposal applied.")
    return redirect("organizer:chat")


@require_POST
def chat_action_cancel(request, action_id):
    with transaction.atomic():
        action = get_object_or_404(ChatAction.objects.select_for_update(), pk=action_id)
        if action.status in {ChatAction.Status.APPLIED, ChatAction.Status.CANCELLED}:
            messages.info(request, "This proposal is already resolved.")
            return redirect("organizer:chat")
        if action.status not in {
            ChatAction.Status.NEEDS_CLARIFICATION,
            ChatAction.Status.AWAITING_SELECTION,
            ChatAction.Status.AWAITING_CONFIRMATION,
        }:
            messages.error(request, "This proposal can no longer be cancelled.")
            return redirect("organizer:chat")
        action.status = ChatAction.Status.CANCELLED
        action.completed_at = timezone.now()
        action.save(update_fields=["status", "completed_at", "updated_at"])
    messages.success(request, "Proposal cancelled. Saved items were not changed.")
    return redirect("organizer:chat")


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
