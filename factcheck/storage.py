"""Egyszerű JSON-alapú tárolás: feldolgozott posztok és jóváhagyási sor."""

import json
from datetime import datetime, timezone

from .config import DATA_DIR
from .models import DraftRecord

DRAFTS_FILE = DATA_DIR / "drafts.json"
SEEN_FILE = DATA_DIR / "seen_posts.json"


def _load(path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def _save(path, payload):
    DATA_DIR.mkdir(exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def seen_post_ids() -> set[str]:
    return set(_load(SEEN_FILE, []))


def mark_seen(post_id: str) -> None:
    ids = seen_post_ids()
    ids.add(post_id)
    _save(SEEN_FILE, sorted(ids))


def load_drafts() -> list[DraftRecord]:
    return [DraftRecord.model_validate(d) for d in _load(DRAFTS_FILE, [])]


def save_drafts(drafts: list[DraftRecord]) -> None:
    _save(DRAFTS_FILE, [d.model_dump(mode="json") for d in drafts])


def add_draft(record: DraftRecord) -> None:
    drafts = load_drafts()
    drafts.append(record)
    save_drafts(drafts)


def next_draft_id() -> str:
    return f"fc-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{len(load_drafts()) + 1}"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
