from django.db import migrations, models

from apps.users.keys import random_link_key


def fill_link_keys(apps, schema_editor):
    """Выдаёт ключи всем существующим пользователям (все они — игроки)."""
    user_model = apps.get_model("users", "User")
    taken = set(
        user_model.objects.exclude(link_key__isnull=True).values_list("link_key", flat=True)
    )
    for pk in list(user_model.objects.filter(link_key__isnull=True).values_list("pk", flat=True)):
        key = random_link_key()
        while key in taken:
            key = random_link_key()
        taken.add(key)
        user_model.objects.filter(pk=pk).update(link_key=key)


class Migration(migrations.Migration):
    dependencies = [("users", "0003_playerprofile_last_minigame_reward_at")]

    operations = [
        migrations.AddField(
            model_name="user",
            name="role",
            field=models.CharField(
                choices=[("player", "Игрок"), ("gift_admin", "Админ подарков")],
                default="player",
                max_length=20,
                verbose_name="Роль",
            ),
        ),
        migrations.AddField(
            model_name="user",
            name="link_key",
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=20,
                null=True,
                unique=True,
                verbose_name="Ключ привязки",
            ),
        ),
        migrations.RunPython(fill_link_keys, migrations.RunPython.noop),
    ]
