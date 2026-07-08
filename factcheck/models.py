"""Adatmodellek: posztok, állítások, ítéletek, posztvázlatok."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class Post(BaseModel):
    """Egy figyelt Instagram-poszt."""

    id: str
    username: str
    politician_name: str = ""
    caption: str = ""
    media_type: str = "IMAGE"
    media_url: Optional[str] = None
    permalink: Optional[str] = None
    timestamp: Optional[str] = None
    like_count: int = 0
    comments_count: int = 0


class Claim(BaseModel):
    """A posztból kinyert egyetlen állítás."""

    text: str = Field(description="Az állítás szó szerint vagy tömören megfogalmazva, magyarul")
    checkable: bool = Field(description="Ellenőrizhető ténystátuszú állítás-e (nem vélemény/keretezés)")
    topic: str = Field(description="Téma, pl. gazdaság, egészségügy, migráció")
    reason: str = Field(description="Rövid indoklás, miért (nem) ellenőrizhető")


class ClaimExtraction(BaseModel):
    post_summary: str = Field(description="A poszt tartalmának 1-2 mondatos összefoglalója magyarul")
    claims: list[Claim] = Field(description="A posztban szereplő állítások")


class Rating(str, Enum):
    IGAZ = "igaz"
    NAGYRESZT_IGAZ = "nagyreszt_igaz"
    FELREVEZETO = "felrevezeto"
    HAMIS = "hamis"
    NEM_ELLENORIZHETO = "nem_ellenorizheto"


class Source(BaseModel):
    title: str
    url: str
    note: str = Field(default="", description="Mit támaszt alá ez a forrás")


class Verdict(BaseModel):
    claim_text: str
    rating: Rating
    summary: str = Field(description="Egymondatos, közérthető ítélet magyarul")
    explanation: str = Field(description="Részletes indoklás a talált adatokkal, magyarul")
    sources: list[Source]
    confidence: str = Field(description="alacsony / közepes / magas")


class PostDraft(BaseModel):
    """Publikálásra váró saját fact-check poszt vázlata."""

    title: str = Field(description="Rövid, figyelemfelkeltő cím a nyitó dia számára")
    slides: list[str] = Field(description="A carousel diák szövegei sorrendben (3-5 dia, dianként max ~350 karakter)")
    caption: str = Field(description="Az Instagram-poszt szöveges leírása hashtagekkel")
    sources_text: str = Field(description="A forráslista, ahogy az utolsó dián megjelenik")


class DraftRecord(BaseModel):
    """Tárolt vázlat a jóváhagyási sorban."""

    id: str
    post: Post
    verdict: Verdict
    draft: PostDraft
    status: str = "pending"  # pending | approved | rejected | exported
    created_at: str = ""
