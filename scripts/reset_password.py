import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "erisa.settings")

import django
django.setup()

from django.contrib.auth import get_user_model

User = get_user_model()

def reset(username: str, password: str):
    u = User.objects.filter(username=username).first()
    if not u:
        print("user not found")
        return
    u.set_password(password)
    u.save(update_fields=["password"])
    print("updated", username)

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 3:
        print("Usage: python scripts/reset_password.py <username> <password>")
    else:
        reset(sys.argv[1], sys.argv[2])

