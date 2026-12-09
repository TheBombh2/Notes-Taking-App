import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class Tag(models.Model):
    class Scope(models.TextChoices):
        PREDEFINED = "predefined", "Predefined"
        COURSE = "course", "Course-specific"

    slug = models.SlugField(max_length=50, unique=True)
    name = models.CharField(max_length=80)
    scope = models.CharField(
        max_length=12,
        choices=Scope.choices,
        default=Scope.PREDEFINED,
        db_index=True,
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class OrganizerList(models.Model):
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ["name", "pk"]
        constraints = [
            models.UniqueConstraint(Lower("name"), name="organizer_list_name_ci_unique")
        ]

    def __str__(self):
        return self.name


class Entry(models.Model):
    class Kind(models.TextChoices):
        NOTE = "note", "Note"
        TASK = "task", "Task"
        REMINDER = "reminder", "Reminder"

    body = models.TextField()
    kind = models.CharField(max_length=12, choices=Kind.choices, default=Kind.NOTE)
    due_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name="entries")
    organizer_list = models.ForeignKey(
        OrganizerList,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="entries",
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.body[:80]


class ReminderSchedule(models.Model):
    class State(models.TextChoices):
        PENDING = "pending", "Pending"
        SENDING = "sending", "Sending"
        ACCEPTED = "accepted", "Accepted by push service"
        MISSED = "missed", "Missed"
        CANCELLED = "cancelled", "Cancelled"

    entry = models.OneToOneField(
        Entry, on_delete=models.CASCADE, related_name="reminder_schedule"
    )
    appointment_at = models.DateTimeField()
    lead_seconds = models.PositiveIntegerField(
        validators=[MinValueValidator(300), MaxValueValidator(2_592_000)]
    )
    send_at = models.DateTimeField(db_index=True)
    state = models.CharField(
        max_length=12, choices=State.choices, default=State.PENDING, db_index=True
    )
    attempt_count = models.PositiveSmallIntegerField(default=0)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    claimed_at = models.DateTimeField(null=True, blank=True)
    eligible_at_dispatch = models.BooleanField(default=False)
    last_error = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(lead_seconds__gte=300)
                & models.Q(lead_seconds__lte=2_592_000),
                name="reminder_lead_within_bounds",
            )
        ]


class PushSubscription(models.Model):
    endpoint = models.URLField(max_length=2048, unique=True)
    p256dh = models.CharField(max_length=512)
    auth = models.CharField(max_length=256)
    user_agent = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    enabled = models.BooleanField(default=True, db_index=True)
    disabled_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Push subscription {self.pk}"


class ChatTurn(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETE = "complete", "Complete"
        FAILED = "failed", "Failed"

    class FailureCode(models.TextChoices):
        RUNTIME_UNAVAILABLE = "runtime_unavailable", "Runtime unavailable"
        TIMEOUT = "timeout", "Timeout"
        INVALID_OUTPUT = "invalid_output", "Invalid output"
        INFERENCE_INTERRUPTED = "inference_interrupted", "Inference interrupted"

    user_text = models.TextField()
    assistant_text = models.TextField(null=True, blank=True)
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    failure_code = models.CharField(
        max_length=32,
        choices=FailureCode.choices,
        null=True,
        blank=True,
    )
    model_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["status"],
                condition=models.Q(status="pending"),
                name="single_pending_chat_turn",
            ),
            models.CheckConstraint(
                condition=(
                    (models.Q(status="pending")
                     & models.Q(assistant_text__isnull=True)
                     & models.Q(failure_code__isnull=True)
                     & models.Q(completed_at__isnull=True))
                    | (models.Q(status="complete")
                       & models.Q(assistant_text__isnull=False)
                       & models.Q(failure_code__isnull=True)
                       & models.Q(completed_at__isnull=False))
                    | (models.Q(status="failed")
                       & models.Q(assistant_text__isnull=True)
                       & models.Q(failure_code__isnull=False)
                       & models.Q(completed_at__isnull=False))
                ),
                name="chat_turn_valid_state",
            )
        ]


class ChatAction(models.Model):
    class Status(models.TextChoices):
        NEEDS_CLARIFICATION = "needs_clarification", "Needs clarification"
        AWAITING_SELECTION = "awaiting_selection", "Awaiting selection"
        AWAITING_CONFIRMATION = "awaiting_confirmation", "Awaiting confirmation"
        APPLIED = "applied", "Applied"
        CANCELLED = "cancelled", "Cancelled"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source_turn = models.OneToOneField(
        ChatTurn,
        on_delete=models.CASCADE,
        related_name="chat_action",
    )
    action_kind = models.CharField(max_length=32)
    payload = models.JSONField(default=dict)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.NEEDS_CLARIFICATION,
        db_index=True,
    )
    candidate_entry_ids = models.JSONField(default=list)
    target_entry = models.ForeignKey(
        Entry,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    target_list = models.ForeignKey(
        OrganizerList,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    target_snapshot = models.JSONField(null=True, blank=True)
    preview = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    (models.Q(status__in=[
                        "needs_clarification",
                        "awaiting_selection",
                        "awaiting_confirmation",
                    ]) & models.Q(completed_at__isnull=True))
                    | (models.Q(status__in=["applied", "cancelled", "failed"])
                       & models.Q(completed_at__isnull=False))
                ),
                name="chat_action_valid_lifecycle",
            ),
        ]

    @property
    def candidate_entries(self):
        if not self.candidate_entry_ids:
            return []
        entries_by_id = Entry.objects.in_bulk(self.candidate_entry_ids)
        return [
            entries_by_id[entry_id]
            for entry_id in self.candidate_entry_ids
            if entry_id in entries_by_id
        ]
