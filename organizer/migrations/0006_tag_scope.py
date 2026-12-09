from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("organizer", "0005_remove_chataction_chat_action_valid_lifecycle_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="tag",
            name="scope",
            field=models.CharField(
                choices=[("predefined", "Predefined"), ("course", "Course-specific")],
                db_index=True,
                default="predefined",
                max_length=12,
            ),
        ),
    ]
