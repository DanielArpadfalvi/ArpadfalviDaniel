"""Beállítások és a figyelt fiókok listája."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "out"
SAMPLE_DIR = ROOT / "sample_data"
ACCOUNTS_FILE = ROOT / "politicians.json"

MODEL = "claude-opus-4-8"


@dataclass
class Account:
    username: str
    name: str
    party: str = ""


@dataclass
class Settings:
    anthropic_api_key: str = field(default_factory=lambda: os.environ.get("ANTHROPIC_API_KEY", ""))
    ig_access_token: str = field(default_factory=lambda: os.environ.get("IG_ACCESS_TOKEN", ""))
    ig_user_id: str = field(default_factory=lambda: os.environ.get("IG_USER_ID", ""))

    @property
    def instagram_configured(self) -> bool:
        return bool(self.ig_access_token and self.ig_user_id)


def load_accounts() -> list[Account]:
    raw = json.loads(ACCOUNTS_FILE.read_text(encoding="utf-8"))
    return [Account(**a) for a in raw["accounts"]]
