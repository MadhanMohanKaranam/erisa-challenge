from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):
    dependencies = [
        ("claims", "0002_flags_notes"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.AddField(
            model_name="claim",
            name="flagged",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="claim",
            name="flagged_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="claim",
            name="flagged_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="flagged_claims", to=settings.AUTH_USER_MODEL),
        ),
        migrations.RenameField(
            model_name="claimnote",
            old_name="user",
            new_name="author",
        ),
        migrations.AddField(
            model_name="claimnote",
            name="updated_at",
            field=models.DateTimeField(auto_now=True),
        ),
    ]

