import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erisa.settings")

import django
django.setup()

from django.core.mail import send_mail
from django.conf import settings

to = sys.argv[1] if len(sys.argv) > 1 else settings.EMAIL_HOST_USER
print("Using SMTP:")
print("  HOST:", settings.EMAIL_HOST)
print("  PORT:", settings.EMAIL_PORT)
print("  USER:", settings.EMAIL_HOST_USER)
print("  FROM:", settings.DEFAULT_FROM_EMAIL)
print("Sending test email to:", to)

sent = send_mail(
    subject="Test email from ERISA",
    message="This is a test email to verify SMTP settings.",
    from_email=settings.DEFAULT_FROM_EMAIL,
    recipient_list=[to],
    fail_silently=False,
)
print("sent:", sent)

