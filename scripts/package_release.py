from __future__ import annotations

import fnmatch
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]

EXCLUDE = {
    "req.pdf",
    "requirements_extracted.txt",
    "*.csv",
    "*.pyc",
    "__pycache__",
    ".venv",
    "venv",
    "staticfiles",
    ".git",
    ".idea",
    ".vscode",
    "release.zip",
}

EXCLUDE_DIRS = {"__pycache__", ".git", ".idea", ".vscode", "staticfiles", "venv", ".venv"}


def should_exclude(path: Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    for pattern in EXCLUDE:
        if fnmatch.fnmatch(Path(rel).name, pattern) or fnmatch.fnmatch(rel, pattern):
            return True
    # Exclude scripts directory from submission unless you want to include
    parts = rel.split("/")
    if parts and parts[0] == "scripts" and not rel.endswith("package_release.py"):
        return True
    return False


def main():
    out = ROOT / "release.zip"
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as zf:
        for path in ROOT.rglob("*"):
            if path.is_dir():
                if path.name in EXCLUDE_DIRS:
                    continue
                # Don't add directories explicitly
                continue
            if should_exclude(path):
                continue
            arc = path.relative_to(ROOT)
            zf.write(path, arcname=str(arc))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()

