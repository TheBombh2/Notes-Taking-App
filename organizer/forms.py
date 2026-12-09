from datetime import timezone as datetime_timezone

from django import forms
from django.utils import timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from organizer.models import Entry, OrganizerList, ReminderSchedule, Tag
from organizer.services.classification import suggest_kind
from organizer.services.reminders import MAX_LEAD_SECONDS, MIN_LEAD_SECONDS


class QuickCaptureForm(forms.Form):
    body = forms.CharField(
        max_length=2000,
        strip=True,
        widget=forms.Textarea(
            attrs={"rows": 2, "placeholder": "Capture a thought, task, or reminder"}
        ),
    )
    kind = forms.ChoiceField(
        choices=Entry.Kind.choices,
        required=False,
        initial=Entry.Kind.NOTE,
        label="Type",
    )
    kind_overridden = forms.BooleanField(required=False, widget=forms.HiddenInput())

    def clean(self):
        cleaned = super().clean()
        body = cleaned.get("body")
        if body and not cleaned.get("kind_overridden"):
            cleaned["kind"] = suggest_kind(body)
        return cleaned


class EntryEditForm(forms.ModelForm):
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.order_by("name"),
        required=False,
        widget=forms.SelectMultiple,
        label="Tags",
    )
    organizer_list = forms.ModelChoiceField(
        queryset=OrganizerList.objects.order_by("name"),
        required=False,
        empty_label="No list",
        label="List",
    )
    due_local = forms.DateTimeField(
        required=False,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        label="Task due date and time",
    )
    appointment_local = forms.DateTimeField(
        required=False,
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"}),
        label="Appointment date and time",
    )
    lead_minutes = forms.IntegerField(
        required=False,
        min_value=MIN_LEAD_SECONDS // 60,
        max_value=MAX_LEAD_SECONDS // 60,
        initial=15,
        label="Remind me this many minutes before",
    )
    timezone_name = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Entry
        fields = ["body", "kind", "tags", "organizer_list"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 3}),
            "kind": forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        timezone_name = self.initial.get("timezone_name") or timezone.get_current_timezone_name()
        try:
            local_timezone = ZoneInfo(timezone_name)
        except (ZoneInfoNotFoundError, ValueError):
            local_timezone = timezone.get_current_timezone()
        if self.instance.due_at:
            self.initial.setdefault(
                "due_local",
                timezone.localtime(self.instance.due_at, local_timezone).strftime(
                    "%Y-%m-%dT%H:%M"
                ),
            )
        try:
            schedule = self.instance.reminder_schedule
        except ReminderSchedule.DoesNotExist:
            schedule = None
        if schedule:
            self.initial["lead_minutes"] = schedule.lead_seconds // 60
            self.initial.setdefault(
                "appointment_local",
                timezone.localtime(schedule.appointment_at, local_timezone).strftime(
                    "%Y-%m-%dT%H:%M"
                ),
            )

    def clean(self):
        cleaned = super().clean()
        kind = cleaned.get("kind")
        timezone_name = cleaned.get("timezone_name") or timezone.get_current_timezone_name()

        if kind == Entry.Kind.TASK:
            due = cleaned.get("due_local")
            if due:
                try:
                    local_timezone = ZoneInfo(timezone_name)
                except (ZoneInfoNotFoundError, ValueError):
                    self.add_error("timezone_name", "Select a valid local timezone.")
                else:
                    wall_time = due.replace(tzinfo=None)
                    original_due = (
                        timezone.localtime(self.instance.due_at, local_timezone).replace(
                            second=0, microsecond=0, tzinfo=None
                        )
                        if self.instance.due_at
                        else None
                    )
                    if original_due == wall_time:
                        cleaned["due_at"] = self.instance.due_at
                    else:
                        aware = wall_time.replace(tzinfo=local_timezone, fold=0)
                        aware_fold1 = wall_time.replace(tzinfo=local_timezone, fold=1)
                        if aware.astimezone(datetime_timezone.utc).astimezone(local_timezone).replace(tzinfo=None) != wall_time:
                            self.add_error("due_local", "This local time does not exist due to a clock change.")
                        elif aware.astimezone(datetime_timezone.utc) != aware_fold1.astimezone(datetime_timezone.utc):
                            self.add_error("due_local", "This local time is ambiguous due to a clock change.")
                        else:
                            cleaned["due_at"] = aware
            else:
                cleaned["due_at"] = None
        else:
            cleaned["due_at"] = None

        if cleaned.get("kind") == Entry.Kind.REMINDER:
            appointment = cleaned.get("appointment_local")
            lead_minutes = cleaned.get("lead_minutes")
            if not appointment:
                self.add_error("appointment_local", "Enter an appointment date and time.")
            if lead_minutes is None:
                self.add_error("lead_minutes", "Enter a reminder lead time.")
            if appointment:
                timezone_name = cleaned.get("timezone_name") or timezone.get_current_timezone_name()
                try:
                    local_timezone = ZoneInfo(timezone_name)
                except (ZoneInfoNotFoundError, ValueError):
                    self.add_error("timezone_name", "Select a valid local timezone.")
                else:
                    wall_time = appointment.replace(tzinfo=None)
                    try:
                        original_schedule = self.instance.reminder_schedule
                    except ReminderSchedule.DoesNotExist:
                        original_schedule = None
                    original_appointment = (
                        timezone.localtime(original_schedule.appointment_at, local_timezone).replace(
                            second=0, microsecond=0, tzinfo=None
                        )
                        if original_schedule
                        else None
                    )
                    if original_appointment == wall_time:
                        cleaned["appointment_at"] = original_schedule.appointment_at
                    else:
                        aware = wall_time.replace(tzinfo=local_timezone, fold=0)
                        aware_fold1 = wall_time.replace(tzinfo=local_timezone, fold=1)
                        if aware.astimezone(datetime_timezone.utc).astimezone(local_timezone).replace(tzinfo=None) != wall_time:
                            self.add_error("appointment_local", "This local time does not exist due to a clock change.")
                        elif aware.astimezone(datetime_timezone.utc) != aware_fold1.astimezone(datetime_timezone.utc):
                            self.add_error("appointment_local", "This local time is ambiguous due to a clock change.")
                        else:
                            cleaned["appointment_at"] = aware
        return cleaned


class PushSubscriptionForm(forms.Form):
    endpoint = forms.URLField(max_length=2048)
    p256dh = forms.CharField(max_length=512, required=False)
    auth = forms.CharField(max_length=256, required=False)
    user_agent = forms.CharField(max_length=300, required=False)
    enabled = forms.BooleanField(required=False, initial=True)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("enabled") and not cleaned.get("p256dh"):
            self.add_error("p256dh", "Subscription keys are required.")
        if cleaned.get("enabled") and not cleaned.get("auth"):
            self.add_error("auth", "Subscription keys are required.")
        return cleaned


class ListNameForm(forms.ModelForm):
    class Meta:
        model = OrganizerList
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(attrs={"maxlength": 100}),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if OrganizerList.objects.filter(name__iexact=name).exists():
            raise forms.ValidationError("A list with this name already exists.")
        return name


class TagFilterForm(forms.Form):
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.order_by("name"),
        to_field_name="slug",
        required=False,
        widget=forms.SelectMultiple,
        label="Filter by tags",
    )
