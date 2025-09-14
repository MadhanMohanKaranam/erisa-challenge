import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erisa.settings")

import django
django.setup()

from django.test import RequestFactory
from claims.forms import RegisterForm, LoginForm

rf = RequestFactory()
req = rf.post("/auth/")

data = {
    "username": "codexuser",
    "email": "codexuser@example.com",
    "password1": "Codex@12345",
    "password2": "Codex@12345",
}

reg = RegisterForm(data)
print("register valid:", reg.is_valid())
if reg.is_valid():
    user = reg.save()
    print("created:", user.username, user.email)
    # Try login
    login = LoginForm({"login": "codexuser", "password": "Codex@12345"}, request=req)
    print("login valid:", login.is_valid())
    print("user:", getattr(login.get_user(), "username", None))
else:
    print(reg.errors)
