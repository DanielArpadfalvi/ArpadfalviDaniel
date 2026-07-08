"""Saját fact-check poszt vázlatának generálása az ítélet alapján."""

import anthropic

from .config import MODEL
from .models import Post, PostDraft, Verdict

SYSTEM = """Magyar fact-checking Instagram-fiók szerkesztője vagy. Az ellenőrzött
állításból és az ítéletből carousel-posztot írsz a SAJÁT fiókunkra.

Stílus:
- Közérthető, tárgyilagos, nem gúnyos és nem pártos. A tényeket hagyod beszélni.
- Rövid mondatok, dianként egy gondolat.
- Az első dia a horog: mit állított a politikus.
- A középső diák: mit mondanak az adatok.
- Az utolsó előtti dia: az ítélet egy mondatban.
- Az utolsó dia: forráslista.
- A caption tartalmazza a lényeget, a forrásokat és 3-5 releváns hashtaget
  (pl. #tenyek #faktcsekk), de politikai oldalra utaló hashtaget SOHA."""


def make_draft(client: anthropic.Anthropic, post: Post, verdict: Verdict) -> PostDraft:
    sources = "\n".join(f"- {s.title}: {s.url}" for s in verdict.sources)
    response = client.messages.parse(
        model=MODEL,
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=SYSTEM,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Politikus: {post.politician_name} (@{post.username})\n"
                    f"Eredeti poszt: {post.permalink or '(nincs link)'}\n"
                    f"Állítás: \"{verdict.claim_text}\"\n"
                    f"Ítélet: {verdict.rating.value}\n"
                    f"Összefoglaló: {verdict.summary}\n"
                    f"Indoklás:\n{verdict.explanation}\n"
                    f"Források:\n{sources}\n\n"
                    "Írd meg a carousel-posztot."
                ),
            }
        ],
        output_format=PostDraft,
    )
    return response.parsed_output
