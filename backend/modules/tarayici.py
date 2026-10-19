"""Modül 1 — Dijital Ayak İzi Tarayıcı."""
import os

from backend.llm import sor
from backend.models import Kayit, Kisi


def web_ara(kisi: Kisi) -> list[Kayit]:
    """Tavily ile web + haber araması (ayda 1.000 ücretsiz kredi, arama başına 1)."""
    if not os.getenv("TAVILY_API_KEY"):
        return []
    from tavily import TavilyClient

    client = TavilyClient(os.getenv("TAVILY_API_KEY"))
    kayitlar = []
    for konu, kaynak in (("general", "web"), ("news", "haber")):
        sonuc = client.search(f'"{kisi.ad_soyad}"', topic=konu, max_results=10)
        for r in sonuc["results"]:
            kayitlar.append(Kayit(kaynak=kaynak, baslik=r["title"], icerik=r["content"], url=r["url"]))
    return kayitlar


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


def tara(kisi: Kisi) -> list[Kayit]:
    kayitlar = []
    for kaynak in (web_ara, sosyal_tara, sizinti_kontrol, llm_sorgula):
        kayitlar += kaynak(kisi)
    return kayitlar
