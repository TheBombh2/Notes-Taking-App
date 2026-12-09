import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("organizer", "0002_tag_organizerlist_entry_organizer_list_entry_tags"),
    ]

    operations = [
        migrations.CreateModel(
            name="ChatTurn",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("user_text", models.TextField()),
                ("assistant_text", models.TextField(blank=True, null=True)),
                ("status", models.CharField(choices=[("pending", "Pending"), ("complete", "Complete"), ("failed", "Failed")], db_index=True, default="pending", max_length=12)),
                ("failure_code", models.CharField(blank=True, choices=[("runtime_unavailable", "Runtime unavailable"), ("timeout", "Timeout"), ("invalid_output", "Invalid output"), ("inference_interrupted", "Inference interrupted")], max_length=32, null=True)),
                ("model_id", models.CharField(blank=True, max_length=100)),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("completed_at", models.DateTimeField(null=True, blank=True)),
            ],
            options={
                "ordering": ["created_at", "pk"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("status",),
                        condition=models.Q(("status", "pending")),
                        name="single_pending_chat_turn",
                    ),
                    models.CheckConstraint(
                        condition=models.Q(
                            models.Q(("status", "pending"), ("assistant_text__isnull", True), ("failure_code__isnull", True), ("completed_at__isnull", True)),
                            models.Q(("status", "complete"), ("assistant_text__isnull", False), ("failure_code__isnull", True), ("completed_at__isnull", False)),
                            models.Q(("status", "failed"), ("assistant_text__isnull", True), ("failure_code__isnull", False), ("completed_at__isnull", False)),
                            _connector="OR",
                        ),
                        name="chat_turn_valid_state",
                    )
                ],
            },
        ),
    ]
