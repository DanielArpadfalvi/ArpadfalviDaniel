"""Állítás-kinyerés: a posztból ellenőrizhető ténystátuszú állítások leválasztása."""

import anthropic

from .config import MODEL
from .models import ClaimExtraction, Post

SYSTEM = """Magyar politikai fact-checking műhely elemzője vagy. A feladatod, hogy egy
politikus Instagram-posztjából kinyerd az állításokat, és minden állításról eldöntsd,
hogy ellenőrizhető ténystátuszú-e.

Ellenőrizhető: konkrét, adatokkal cáfolható vagy igazolható kijelentés (számok,
statisztikák, események, jogszabályok, idézetek).
Nem ellenőrizhető: vélemény, értékítélet, keretezés, jóslat, szándéknyilatkozat.

Légy szigorú: csak azt jelöld ellenőrizhetőnek, ami tényleg adatokkal eldönthető."""


def extract_claims(client: anthropic.Anthropic, post: Post) -> ClaimExtraction:
    content: list[dict] = []
    if post.media_url and post.media_type == "IMAGE":
        content.append({"type": "image", "source": {"type": "url", "url": post.media_url}})
    content.append(
        {
            "type": "text",
            "text": (
                f"Politikus: {post.politician_name} (@{post.username})\n"
                f"Poszt szövege:\n---\n{post.caption}\n---\n"
                "Nyerd ki az állításokat a fenti poszt szövegéből"
                + (" és a csatolt képből" if post.media_url else "")
                + "."
            ),
        }
    )

    response = client.messages.parse(
        model=MODEL,
        max_tokens=4096,
        thinking={"type": "adaptive"},
        system=SYSTEM,
        messages=[{"role": "user", "content": content}],
        output_format=ClaimExtraction,
    )
    return response.parsed_output
