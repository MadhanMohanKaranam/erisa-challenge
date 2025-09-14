import os
import sys
from pathlib import Path
import django

# Ensure project root is on sys.path so 'erisa' package is importable
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erisa.settings")
django.setup()

from django.contrib.auth import get_user_model, authenticate

User = get_user_model()

username = "testuser"
email = "testuser@example.com"
password = "Passw0rd!X"

u, created = User.objects.get_or_create(username=username, defaults={"email": email})
if not created:
    u.email = email
u.set_password(password)
u.is_active = True
u.save()

print("created:" if created else "updated:", u.username)

print("auth by username:", bool(authenticate(username=username, password=password)))
print("auth by case-insensitive username:", bool(authenticate(username=username.upper(), password=password)))
print("auth by email (lookup):", end=" ")
lookup = User.objects.filter(email__iexact=email).first()
ok = False
if lookup:
    ok = bool(authenticate(username=lookup.username, password=password))
print(ok)
