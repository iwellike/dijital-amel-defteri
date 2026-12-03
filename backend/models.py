from datetime import date, datetime, timezone
from typing import Optional

import sqlalchemy as sa
from pydantic import BaseModel
from sqlmodel import Field, SQLModel


def _simdi() -> datetime:
    return datetime.now(timezone.utc)


class Kisi(BaseModel):
    """POST /defter girdisi — tablo değil."""

    ad_soyad: str = Field(min_length=1, max_length=120)
    # max_length=20: tek taramada tetiklenen dis API/Playwright cagrisi sayisini sinirlar
    kullanici_adlari: list[str] = Field(default_factory=list, max_length=20)
    eposta: Optional[str] = None
    # Ayni isimli baska kisilerle karismamasi icin: sehir/meslek/isveren gibi ayirt edici bilgi
    ek_bilgi: Optional[str] = Field(default=None, max_length=300)


class GirisIstek(BaseModel):
    """POST /giris girdisi — tablo değil."""

    eposta: str


class DogrulaIstek(BaseModel):
    """POST /dogrula girdisi — tablo değil."""

    eposta: str
    kod: str


class TovbeDurumIstek(BaseModel):
    """PATCH /tovbe/{id} girdisi — tablo değil."""

    durum: str


class KayitItirazIstek(BaseModel):
    """PATCH /kayit/{id} girdisi — tablo değil."""

    itiraz_edildi: bool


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
    # asama: su an taranan kaynak (web | haber | sosyal | sizinti | llm), bittiğinde None
    asama: Optional[str] = None
    # kaynak başına hata mesajları ("web: ConnectionError: ..." gibi) — tarama durmaz, kaydedilir
    hatalar: list[str] = Field(default_factory=list, sa_column=sa.Column(sa.JSON))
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
    # True: arama/tahmin sonucu (farkli kisiye ait olabilir) - kullanicinin verdigi
    # kesin bir kimlik bilgisiyle (gercek kullanici adi) dogrudan bulunmadi
    supheli: bool = False
    # eslesme: bu kayit gercekten kisiye mi ait yoksa ayni/benzer isimli baska biri mi -
    # "yuksek" | "dusuk" | "belirsiz" (ek_bilgi verilmediyse hep "belirsiz")
    eslesme: Optional[str] = None
    # LLM'in duygu/dogruluk/risk/eslesme etiketlerini neden verdigine dair kisa gerekce
    gerekce: Optional[str] = None
    # Kullanici "bu etiket yanlis" dedi mi (LLM etiketleme hatasi bildirimi)
    itiraz_edildi: bool = False


class DogrulamaKodu(SQLModel, table=True):
    """E-posta doğrulama kodu — eposta başına tek aktif satır."""

    id: Optional[int] = Field(default=None, primary_key=True)
    eposta: str = Field(index=True)
    kod_hash: str
    son_gecerlilik: datetime
    deneme_sayisi: int = 0


class Oturum(SQLModel, table=True):
    """Doğrulanmış e-posta için oturum token'ı (HttpOnly cookie değeri)."""

    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(index=True, unique=True)
    eposta: str = Field(index=True)
    son_gecerlilik: datetime


class TovbeOnerisi(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    kayit_id: Optional[int] = Field(default=None, foreign_key="kayit.id")
    # aksiyon: kaldirma_talebi | arama_motoru | kvkk | anti_seo | gizlilik
    aksiyon: str
    taslak: str
    # durum: yapilacak | yapildi | yoksay
    durum: str = "yapilacak"
