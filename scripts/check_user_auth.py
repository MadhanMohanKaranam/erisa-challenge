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

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password

User = get_user_model()

for u in User.objects.all().order_by('-id')[:5]:
    print(u.id, u.username, u.email, u.is_active, u.password[:30] + '...')
    # Try checking a list of likely passwords (for debugging only)
    for pw in [u.username, u.username + '123', 'Password123', 'Passw0rd!X']:
        print('  try', pw, '->', check_password(pw, u.password))
