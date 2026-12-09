import django.db.models.deletion
import django.utils.timezone
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("organizer", "0003_chatturn"),
    ]

    operations = [
        migrations.CreateModel(
            name="ChatAction",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("action_kind", models.CharField(max_length=32)),
                ("payload", models.JSONField(default=dict)),
                ("status", models.CharField(choices=[("needs_clarification", "Needs clarification"), ("awaiting_selection", "Awaiting selection"), ("awaiting_confirmation", "Awaiting confirmation"), ("applied", "Applied"), ("cancelled", "Cancelled"), ("failed", "Failed")], db_index=True, default="needs_clarification", max_length=24)),
                ("candidate_entry_ids", models.JSONField(default=list)),
                ("target_snapshot", models.JSONField(blank=True, null=True)),
                ("preview", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("source_turn", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="chat_action", to="organizer.chatturn")),
                ("target_entry", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to="organizer.entry")),
                ("target_list", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to="organizer.organizerlist")),
            ],
            options={
                "constraints": [
                    models.CheckConstraint(
                        condition=(
                            models.Q(status__in=["needs_clarification", "awaiting_selection", "awaiting_confirmation"], completed_at__isnull=True)
                            | models.Q(status__in=["applied", "cancelled", "failed"], completed_at__isnull=False)
                        ),
                        name="chat_action_valid_lifecycle",
                    ),
                ],
            },
        ),
    ]
