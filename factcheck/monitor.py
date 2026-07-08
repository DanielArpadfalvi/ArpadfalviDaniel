"""Posztfigyelés.

Két mód:
- Éles: Instagram Graph API "Business Discovery" végpont — más professzionális
  (business/creator) fiókok nyilvános posztjainak lekérése felhasználónév alapján.
  Ehhez saját IG professzionális fiók + access token kell.
- Mock: a sample_data/ könyvtár JSON-fájljaiból olvas, API nélkül demózható.
"""

import json

import requests

from .config import SAMPLE_DIR, Account, Settings
from .models import Post

GRAPH_URL = "https://graph.facebook.com/v21.0"
MEDIA_FIELDS = "id,caption,media_type,media_url,permalink,timestamp,like_count,comments_count"


def fetch_posts_live(settings: Settings, account: Account, limit: int = 5) -> list[Post]:
    """Nyilvános posztok lekérése a Business Discovery API-val."""
    fields = (
        f"business_discovery.username({account.username})"
        f"{{media.limit({limit}){{{MEDIA_FIELDS}}}}}"
    )
    resp = requests.get(
        f"{GRAPH_URL}/{settings.ig_user_id}",
        params={"fields": fields, "access_token": settings.ig_access_token},
        timeout=30,
    )
    resp.raise_for_status()
    payload = resp.json()
    media = payload.get("business_discovery", {}).get("media", {}).get("data", [])
    return [
        Post(username=account.username, politician_name=account.name, **item)
        for item in media
    ]


def fetch_posts_mock(account: Account, limit: int = 5) -> list[Post]:
    """Mock posztok a sample_data/ könyvtárból."""
    path = SAMPLE_DIR / f"{account.username}.json"
    if not path.exists():
        return []
    items = json.loads(path.read_text(encoding="utf-8"))
    posts = [
        Post(username=account.username, politician_name=account.name, **item)
        for item in items
    ]
    return posts[:limit]


def fetch_posts(settings: Settings, account: Account, limit: int = 5, mock: bool = False) -> list[Post]:
    if mock or not settings.instagram_configured:
        return fetch_posts_mock(account, limit)
    return fetch_posts_live(settings, account, limit)
