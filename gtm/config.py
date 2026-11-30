"""Load YAML config once, and the .env file if present."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
OUT = ROOT / "out"


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@lru_cache
def settings() -> dict[str, Any]:
    return load_yaml(CONFIG / "settings.yaml")


@lru_cache
def assumptions() -> dict[str, Any]:
    return load_yaml(CONFIG / "assumptions.yaml")


@lru_cache
def brand() -> dict[str, Any]:
    return load_yaml(CONFIG / "brand.yaml")


def load_env(path: Path = ROOT / ".env") -> None:
    """Minimal .env reader. Real environment variables win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split(" #")[0].strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


def env_flag(name: str) -> bool:
    return os.environ.get(name, "0").strip().lower() in {"1", "true", "yes"}


def db_path() -> Path:
    raw = Path(os.environ.get("GTM_DB") or "data/gtm.db")
    return raw if raw.is_absolute() else ROOT / raw
