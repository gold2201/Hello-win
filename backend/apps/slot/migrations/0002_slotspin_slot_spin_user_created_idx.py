from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("slot", "0001_initial")]

    operations = [
        migrations.AddIndex(
            model_name="slotspin",
            index=models.Index(fields=["user", "-created_at"], name="slot_spin_user_created_idx"),
        ),
    ]
