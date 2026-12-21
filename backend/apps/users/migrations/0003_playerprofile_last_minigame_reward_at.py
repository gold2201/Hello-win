from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("users", "0002_alter_user_is_active")]

    operations = [
        migrations.AddField(
            model_name="playerprofile",
            name="last_minigame_reward_at",
            field=models.DateTimeField(
                blank=True, null=True, verbose_name="Последняя награда мини-игры"
            ),
        ),
    ]
