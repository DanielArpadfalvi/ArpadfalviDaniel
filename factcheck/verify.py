"""Tényellenőrzés: webkereséses kutatás + strukturált ítélet.

Két lépés:
1. Kutatás — Claude a szerveroldali webkereső eszközzel forrásokat gyűjt
   (streamelve, mert hosszú lehet; pause_turn esetén folytatja).
2. Strukturálás — a kutatási jegyzetből Verdict objektum készül.
"""

import anthropic

from .config import MODEL
from .models import Claim, Post, Verdict

RESEARCH_SYSTEM = """Magyar politikai fact-checker vagy. Egy politikusi állítás
igazságtartalmát kell ellenőrizned webkereséssel.

Elvárások:
- Részesítsd előnyben a hivatalos, elsődleges forrásokat: KSH, Eurostat, MNB,
  Magyar Közlöny, EU-s intézmények, nemzetközi szervezetek (OECD, WHO, IMF).
- Másodlagosan megbízható fact-check oldalak (pl. Lakmusz) és nagy hírügynökségek.
- Minden lényeges megállapításhoz add meg a konkrét forrás URL-jét.
- Ha az adatok ellentmondanak egymásnak, jelezd.
- Ha az állítás nem dönthető el megbízhatóan, mondd ki őszintén.

A végén foglald össze: mit állít a politikus, mit mondanak az adatok, és milyen
minősítést javasolsz (igaz / nagyrészt igaz / félrevezető / hamis / nem ellenőrizhető)."""

WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search", "max_uses": 8}


def _research(client: anthropic.Anthropic, post: Post, claim: Claim) -> str:
    """Webkereséses kutatás; a teljes szöveges elemzést adja vissza."""
    messages = [
        {
            "role": "user",
            "content": (
                f"Ellenőrizendő állítás: \"{claim.text}\"\n"
                f"Elhangzott: {post.politician_name} (@{post.username}) Instagram-posztjában"
                + (f", {post.timestamp}" if post.timestamp else "")
                + f".\nTéma: {claim.topic}\n\n"
                "Ellenőrizd az állítást webkereséssel, és írd meg a részletes elemzést."
            ),
        }
    ]

    for _ in range(5):  # pause_turn folytatások korlátja
        with client.messages.stream(
            model=MODEL,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            system=RESEARCH_SYSTEM,
            tools=[WEB_SEARCH_TOOL],
            messages=messages,
        ) as stream:
            response = stream.get_final_message()
        if response.stop_reason != "pause_turn":
            break
        messages = [messages[0], {"role": "assistant", "content": response.content}]

    return "\n".join(b.text for b in response.content if b.type == "text")


def _structure(client: anthropic.Anthropic, claim: Claim, research_notes: str) -> Verdict:
    """A szabad szöveges kutatási jegyzet strukturált Verdict-té alakítása."""
    response = client.messages.parse(
        model=MODEL,
        max_tokens=4096,
        thinking={"type": "adaptive"},
        messages=[
            {
                "role": "user",
                "content": (
                    f"Állítás: \"{claim.text}\"\n\n"
                    f"Kutatási jegyzet:\n---\n{research_notes}\n---\n\n"
                    "Készíts a fenti kutatás alapján strukturált fact-check ítéletet. "
                    "A claim_text mező az eredeti állítás legyen. Csak olyan forrást "
                    "vegyél fel, ami a jegyzetben konkrét URL-lel szerepel."
                ),
            }
        ],
        output_format=Verdict,
    )
    return response.parsed_output


def verify_claim(client: anthropic.Anthropic, post: Post, claim: Claim) -> Verdict:
    notes = _research(client, post, claim)
    return _structure(client, claim, notes)
