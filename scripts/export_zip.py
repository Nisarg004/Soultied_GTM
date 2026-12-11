"""Zip the repo for submission, without secrets, databases or generated files."""
from __future__ import annotations

import zipfile
from pathlib import Path

from gtm.config import ROOT

NAME = "soultied-gtm"
SKIP_DIRS = {".git", ".venv", "out", "data", "local", "__pycache__", ".pytest_cache", ".superpowers", ".claude", "graphify-out"}
SKIP_SUFFIXES = {".pyc", ".zip", ".db", ".db-wal", ".db-shm", ".log"}
SKIP_NAMES = {".DS_Store", "secrets.toml"}


def wanted(path: Path) -> bool:
    if SKIP_DIRS & set(path.parts) or path.name in SKIP_NAMES:
        return False
    if path.name.startswith(".env") and path.name != ".env.example":
        return False
    return not any(path.name.endswith(suffix) for suffix in SKIP_SUFFIXES)


def build(root: Path, target: Path) -> Path:
    files = sorted(p for p in root.rglob("*") if p.is_file() and not p.is_symlink() and wanted(p.relative_to(root)))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, f"{NAME}/{path.relative_to(root)}")
    return target


if __name__ == "__main__":
    made = build(ROOT, ROOT / f"{NAME}.zip")
    print(f"Wrote {made} ({made.stat().st_size / 1_000_000:.1f} MB)")
