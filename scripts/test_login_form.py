import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erisa.settings")

import django
django.setup()

from claims.forms import LoginForm
from django.test import RequestFactory
from django.contrib.auth import get_user_model

User = get_user_model()

u, _ = User.objects.get_or_create(username="testuser", defaults={"email": "testuser@example.com"})
u.set_password("Passw0rd!X")
u.save()

rf = RequestFactory()
req = rf.post("/auth/", data={"form": "login"})

form = LoginForm({"login": "testuser", "password": "Passw0rd!X"}, request=req)
print("valid:", form.is_valid())
print("errors:", form.errors)
print("user:", getattr(form.get_user(), "username", None))

form2 = LoginForm({"login": "testuser@example.com", "password": "Passw0rd!X"}, request=req)
print("valid-email:", form2.is_valid())
print("errors2:", form2.errors)
print("user2:", getattr(form2.get_user(), "username", None))

# Existing user check (if present)
try:
    User.objects.get(username="arjun11")
except User.DoesNotExist:
    pass
else:
    form3 = LoginForm({"login": "arjun11", "password": "Arjun@12345"}, request=req)
    print("valid-arjun:", form3.is_valid())
    print("errors3:", form3.errors)
    print("user3:", getattr(form3.get_user(), "username", None))
