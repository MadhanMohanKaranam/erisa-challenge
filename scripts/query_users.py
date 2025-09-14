import sqlite3
from pathlib import Path

db_path = Path(__file__).resolve().parents[1] / "db.sqlite3"
conn = sqlite3.connect(str(db_path))
cur = conn.cursor()
cur.execute(
    "SELECT id, username, email, is_active, password FROM auth_user ORDER BY id DESC LIMIT 20"
)
rows = cur.fetchall()
for r in rows:
    print(r)

