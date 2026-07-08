"""Carousel-diák renderelése PNG képekké (1080x1350, Instagram-arány)."""

import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import OUT_DIR
from .models import DraftRecord, Rating

W, H = 1080, 1350
MARGIN = 90

BG = (18, 24, 38)
FG = (240, 240, 240)
ACCENT = {
    Rating.IGAZ: (46, 160, 67),
    Rating.NAGYRESZT_IGAZ: (130, 170, 60),
    Rating.FELREVEZETO: (222, 160, 30),
    Rating.HAMIS: (200, 55, 55),
    Rating.NEM_ELLENORIZHETO: (120, 120, 130),
}
RATING_LABEL = {
    Rating.IGAZ: "IGAZ",
    Rating.NAGYRESZT_IGAZ: "NAGYRÉSZT IGAZ",
    Rating.FELREVEZETO: "FÉLREVEZETŐ",
    Rating.HAMIS: "HAMIS",
    Rating.NEM_ELLENORIZHETO: "NEM ELLENŐRIZHETŐ",
}

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(str(FONT_DIR / name), size)
    except OSError:
        return ImageFont.load_default(size)


def _draw_slide(text: str, footer: str, accent: tuple, title: str | None = None) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 14], fill=accent)

    y = MARGIN + 30
    if title:
        for line in textwrap.wrap(title, width=24):
            d.text((MARGIN, y), line, font=_font(64, bold=True), fill=accent)
            y += 82
        y += 30

    body_font = _font(44)
    for para in text.split("\n"):
        for line in textwrap.wrap(para, width=42) or [""]:
            d.text((MARGIN, y), line, font=body_font, fill=FG)
            y += 62
        y += 12

    d.text((MARGIN, H - MARGIN), footer, font=_font(30), fill=(150, 155, 170))
    return img


def render_carousel(record: DraftRecord) -> Path:
    """A vázlat diáit PNG-ként az out/<draft_id>/ könyvtárba rendereli."""
    out_dir = OUT_DIR / record.id
    out_dir.mkdir(parents=True, exist_ok=True)
    accent = ACCENT[record.verdict.rating]
    footer = "Fact-check | minden forras az utolso dian"

    slides: list[Image.Image] = []
    slides.append(
        _draw_slide(
            f"{record.post.politician_name} azt állította:\n\n„{record.verdict.claim_text}”",
            footer,
            accent,
            title=record.draft.title,
        )
    )
    for body in record.draft.slides:
        slides.append(_draw_slide(body, footer, accent))
    slides.append(
        _draw_slide(
            record.draft.sources_text,
            footer,
            accent,
            title=f"Ítélet: {RATING_LABEL[record.verdict.rating]}",
        )
    )

    for i, img in enumerate(slides, 1):
        img.save(out_dir / f"slide_{i:02d}.png")

    (out_dir / "caption.txt").write_text(record.draft.caption, encoding="utf-8")
    return out_dir
