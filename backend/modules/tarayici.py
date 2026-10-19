"""Modül 1 — Dijital Ayak İzi Tarayıcı."""
import os
from collections.abc import Iterator

from backend.llm import sor
from backend.models import Kayit, Kisi


def _tavily_ara(kisi: Kisi, konu: str, kaynak: str) -> list[Kayit]:
    """Tavily ile arama (ayda 1.000 ücretsiz kredi, arama başına 1)."""
    if not os.getenv("TAVILY_API_KEY"):
        return []
    from tavily import TavilyClient

    client = TavilyClient(os.getenv("TAVILY_API_KEY"))
    sonuc = client.search(f'"{kisi.ad_soyad}"', topic=konu, max_results=10)
    return [Kayit(kaynak=kaynak, baslik=r["title"], icerik=r["content"], url=r["url"]) for r in sonuc["results"]]


def web_ara(kisi: Kisi) -> list[Kayit]:
    return _tavily_ara(kisi, "general", "web")


def haber_ara(kisi: Kisi) -> list[Kayit]:
    return _tavily_ara(kisi, "news", "haber")


def sosyal_tara(kisi: Kisi) -> list[Kayit]:
    # TODO: açık profiller — Playwright/Apify
    return []


def sizinti_kontrol(kisi: Kisi) -> list[Kayit]:
    # TODO: Have I Been Pwned — API erişim şartları DOĞRULANACAK
    return []


def llm_sorgula(kisi: Kisi) -> list[Kayit]:
    """Her modele 'X kimdir?' diye sorar; her cevap ayrı bir iz.
    Hangi modellere sorulacağı: LLM_SORGU_SAGLAYICILARI=gemini,claude"""
    saglayicilar = os.getenv("LLM_SORGU_SAGLAYICILARI", "gemini").split(",")
    kayitlar = []
    for s in saglayicilar:
        s = s.strip()
        try:
            cevap = sor(f"{kisi.ad_soyad} kimdir? Bildiklerini kısaca yaz.", saglayici=s)
        except Exception as e:  # anahtar yoksa / kota dolduysa diğerlerine devam
            print(f"[llm_sorgula] {s} atlandı: {e}")
            continue
        kayitlar.append(Kayit(kaynak="llm", baslik=f"{s}: {kisi.ad_soyad} kimdir?", icerik=cevap))
    return kayitlar


KAYNAK_FONKSIYONLARI = {
    "web": web_ara,
    "haber": haber_ara,
    "sosyal": sosyal_tara,
    "sizinti": sizinti_kontrol,
    "llm": llm_sorgula,
}


def tara_ilerlemeli(kisi: Kisi) -> Iterator[tuple[str, list[Kayit], str | None]]:
    """Kaynakları sırayla çalıştırır; her biri bitince (asama, kayitlar, hata) üretir.
    Bir kaynak hata verirse tarama durmaz, hata metni döner ve sıradaki kaynağa geçilir."""
    for asama, fonksiyon in KAYNAK_FONKSIYONLARI.items():
        try:
            yield asama, fonksiyon(kisi), None
        except Exception as e:
            yield asama, [], str(e)
