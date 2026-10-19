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


PROFIL_URL = {
    "instagram": "https://www.instagram.com/{kullanici_adi}/",
    "x": "https://x.com/{kullanici_adi}",
    "github": "https://github.com/{kullanici_adi}",
}
BIO_SECICILER = {
    "instagram": "meta[property='og:description']",
    "x": "meta[property='og:description']",
    "github": "meta[property='og:description'], .p-note.user-profile-bio",
}
# Instagram/X var olmayan kullanıcı için de 200 döner; ayırt edici tek işaret
# bio meta etiketinin hiç bulunmaması. GitHub düzgün 404 verdiği için buna
# girmiyor (boş bio GitHub'da normal bir profilde de olabilir).
ACIKLAMA_SART = {"instagram", "x"}


def _profil_ara(sayfa, platform: str, kullanici_adi: str) -> Kayit | None:
    """Tek bir herkese açık profil sayfasını kontrol eder; giriş yapmaz."""
    url = PROFIL_URL[platform].format(kullanici_adi=kullanici_adi)
    yanit = sayfa.goto(url, wait_until="domcontentloaded", timeout=15000)
    durum = yanit.status if yanit else None

    if durum == 404:
        return None  # profil yok — geçerli bir sonuç, hata değil
    if durum is None or not (200 <= durum < 300):
        raise RuntimeError(f"erişilemedi (HTTP {durum})")  # engellenme/limit — çağıran taraf loglar

    eleman = sayfa.query_selector(BIO_SECICILER[platform])
    aciklama = (eleman.get_attribute("content") or eleman.inner_text() or "").strip() if eleman else ""

    if platform in ACIKLAMA_SART and not aciklama:
        return None  # bu platformlarda açıklama yoksa profil de yok demektir

    return Kayit(
        kaynak="sosyal",
        baslik=f"{platform}: @{kullanici_adi}",
        icerik=aciklama or "(profil bulundu, açıklama alınamadı)",
        url=url,
    )


def sosyal_tara(kisi: Kisi) -> list[Kayit]:
    """Instagram/X/GitHub'da herkese açık profil var mı diye bakar; giriş yapmaz.
    Bir platform engellerse o kontrolü atlar, diğerlerine devam eder."""
    if not kisi.kullanici_adlari:
        return []

    from playwright.sync_api import sync_playwright

    kayitlar: list[Kayit] = []
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        baglam = tarayici.new_context(user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
        ))
        sayfa = baglam.new_page()
        for kullanici_adi in kisi.kullanici_adlari:
            for platform in PROFIL_URL:
                try:
                    kayit = _profil_ara(sayfa, platform, kullanici_adi)
                except Exception as e:  # engellenme / zaman aşımı / ağ sorunu — atla
                    print(f"[sosyal_tara] {platform}/{kullanici_adi} atlandı: {e}")
                    continue
                if kayit:
                    kayitlar.append(kayit)
        baglam.close()
        tarayici.close()

    return kayitlar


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
