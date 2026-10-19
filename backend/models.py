from datetime import date, datetime, timezone
from typing import Optional

import sqlalchemy as sa
from pydantic import BaseModel
from sqlmodel import Field, SQLModel


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


class Kisi(BaseModel):
    """POST /defter girdisi — tablo değil."""

    ad_soyad: str
    kullanici_adlari: list[str] = []
    eposta: Optional[str] = None


class Kullanici(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    eposta: Optional[str] = None
    ad_soyad: str
    kullanici_adlari: list[str] = Field(default_factory=list, sa_column=sa.Column(sa.JSON))
    olusturma: datetime = Field(default_factory=_simdi)


class Tarama(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    kullanici_id: int = Field(foreign_key="kullanici.id")
    tarih: datetime = Field(default_factory=_simdi)
    # durum: bekliyor | calisiyor | bitti | hata
    durum: str = "bekliyor"
    risk_skoru: Optional[int] = None


class Kayit(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    tarama_id: Optional[int] = Field(default=None, foreign_key="tarama.id")
    # kaynak: web | haber | sosyal | sizinti | llm
    kaynak: str
    baslik: str
    icerik: str
    url: Optional[str] = None
    tarih: Optional[date] = None
    # Modül 2 doldurur
    # duygu: olumlu | olumsuz | notr
    duygu: Optional[str] = None
    # dogruluk: dogru | yanlis | supheli
    dogruluk: Optional[str] = None
    # risk: veri_ifsasi | itibar | eski_icerik | yok
    risk: Optional[str] = None


class TovbeOnerisi(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    kayit_id: Optional[int] = Field(default=None, foreign_key="kayit.id")
    # aksiyon: kaldirma_talebi | arama_motoru | kvkk | anti_seo | gizlilik
    aksiyon: str
    taslak: str
    # durum: yapilacak | yapildi | yoksay
    durum: str = "yapilacak"
