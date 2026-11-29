"""Modül 1 — Dijital Ayak İzi Tarayıcı."""
import concurrent.futures
import os
import re
from collections.abc import Iterator
from datetime import date

from backend.llm import sor
from backend.models import Kayit, Kisi


def _turkce_kucuk(metin: str) -> str:
    """str.casefold() Turkce karakterleri yanlis kucultur: buyuk 'I' -> 'i' yapar (locale'den
    bagimsiz calisir), oysa Turkce'de 'ı' olmali - bu yuzden "TIKIR" gibi buyuk-harfli gercek
    sonuclar filtreden yanlislikla elenebiliyordu. Once Turkceye ozel harfleri duzelt, sonra
    casefold uygula."""
    return metin.replace("İ", "i").replace("I", "ı").casefold()


def _ad_soyad_geciyor_mu(baslik: str, ad_soyad: str) -> bool:
    """Tavily/Google '\"tam ifade\"' sorgusuna ragmen alakasiz icerikleri de dondurebiliyor
    (anlamsal arama, kesin ifade eslesmesi degil). Sadece BASLIKTA ariyoruz, icerikte (content)
    degil: content alani bazen bir sayfanin TUM dokumu (orn. bir X profilinin butun feed'i,
    "ilgili hesaplar" listesi) - o kadar uzun/gurultulu ki ad-soyad tesaduefen bitisik gecebilir
    ama sayfa o kisi hakkinda olmayabilir. Baslik ("Ad Soyad (@kullanici) - Platform") kisa ve
    guvenilir bir sinyal."""
    return _turkce_kucuk(ad_soyad) in _turkce_kucuk(baslik)


def _tavily_ara(
    kisi: Kisi, konu: str, kaynak: str, alan_kisiti: list[str] | None = None, supheli: bool = False
) -> list[Kayit]:
    """Tavily ile arama (ayda 1.000 ücretsiz kredi, arama başına 1)."""
    if not os.getenv("TAVILY_API_KEY"):
        return []
    from tavily import TavilyClient

    client = TavilyClient(os.getenv("TAVILY_API_KEY"))
    ekstra = {"include_domains": alan_kisiti} if alan_kisiti else {}
    sonuc = client.search(f'"{kisi.ad_soyad}"', topic=konu, max_results=10, **ekstra)
    return [
        # ad-soyad baslikta GECMESI kimlik dogrulamasi degil, sadece isim eslesmesi - ayni
        # isimli baska biri de cikabilir (ozellikle sosyal medya aramasinda). supheli caller'a
        # birakilir; eslesme karari Modul 2'de (ek_bilgi ile) yapilir.
        Kayit(kaynak=kaynak, baslik=r["title"], icerik=r["content"], url=r["url"], supheli=supheli)
        for r in sonuc["results"]
        if _ad_soyad_geciyor_mu(r["title"], kisi.ad_soyad)
    ]


def _ek_bilgi_ile_ara(kisi: Kisi, konu: str = "general", kaynak: str = "web") -> list[Kayit]:
    """Ek bilgi (universite/isveren/sehir vb. - ne verilmisse) ile ad-soyadi BIRLIKTE arar.
    Bu kombinasyon tek basina ad-soyad aramasindan cok daha guclu bir kimlik sinyalidir: ornegin
    kisinin calistigi universitenin kendi sayfasinda bir proje/duyuruda adinin gectigi bir sonuc,
    ya da ek bilgiyle ilgili bir haber. Hem baslikta ad-soyad HEM icerikte en az bir ek_bilgi
    kelimesi gecmesi sart - ama bu da kesin kanit degil (sayfa uzun/gurultuluyse kelime tesaduefen
    gecebilir, ornegin bir sehir adi), supheli=True kalir; Modul 2'deki LLM asil eslesme kararini verir."""
    ek_bilgi = (kisi.ek_bilgi or "").strip()
    if not ek_bilgi or not os.getenv("TAVILY_API_KEY"):
        return []
    from tavily import TavilyClient

    kelimeler = {k for k in re.split(r"\W+", ek_bilgi.lower()) if len(k) > 2}
    if not kelimeler:
        return []

    client = TavilyClient(os.getenv("TAVILY_API_KEY"))
    sonuc = client.search(f'"{kisi.ad_soyad}" {ek_bilgi}', topic=konu, max_results=10)
    kayitlar = []
    for r in sonuc["results"]:
        if not _ad_soyad_geciyor_mu(r["title"], kisi.ad_soyad):
            continue
        metin = (r["title"] + " " + r["content"]).lower()
        if not any(k in metin for k in kelimeler):
            continue
        kayitlar.append(Kayit(kaynak=kaynak, baslik=r["title"], icerik=r["content"], url=r["url"], supheli=True))
    return kayitlar


def _benzersiz(kayitlar: list[Kayit]) -> list[Kayit]:
    gorulen_url: set[str] = set()
    benzersiz = []
    for k in kayitlar:
        if k.url in gorulen_url:
            continue
        gorulen_url.add(k.url)
        benzersiz.append(k)
    return benzersiz


SOSYAL_ARAMA_ALANLARI = [
    "instagram.com", "x.com", "github.com", "tiktok.com", "linkedin.com", "facebook.com",
    "pinterest.com", "youtube.com", "threads.net", "reddit.com",
    "medium.com", "behance.net", "eksisozluk.com", "quora.com", "twitch.tv",
]


def _google_ara(kisi: Kisi, alan_kisiti: list[str], kaynak: str = "sosyal") -> list[Kayit]:
    """Google Programmable Search (gunde 100 sorgu ucretsiz) - Tavily'nin aksine tirnakli
    sorguyu gercekten tam ifade eslesmesi olarak yorumluyor, bu yuzden daha az yanlis-pozitif verir."""
    anahtar = os.getenv("GOOGLE_API_KEY")
    motor_id = os.getenv("GOOGLE_CSE_ID")
    if not anahtar or not motor_id:
        return []
    import httpx

    sorgu = f'"{kisi.ad_soyad}" (' + " OR ".join(f"site:{d}" for d in alan_kisiti) + ")"
    yanit = httpx.get(
        "https://www.googleapis.com/customsearch/v1",
        params={"key": anahtar, "cx": motor_id, "q": sorgu, "num": 10},
        timeout=15,
    )
    yanit.raise_for_status()
    return [
        # supheli=True: baslikta isim gecmesi kimlik dogrulamasi degil, ayni isimli baska
        # birinin hesabi da cikabilir - eslesme karari Modul 2'de (ek_bilgi ile) yapilir.
        Kayit(kaynak=kaynak, baslik=r["title"], icerik=r.get("snippet", ""), url=r["link"], supheli=True)
        for r in yanit.json().get("items", [])
        if _ad_soyad_geciyor_mu(r["title"], kisi.ad_soyad)
    ]


_TURKCE_ASCII = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")


def _kullanici_adi_tahminleri(ad_soyad: str) -> list[str]:
    """Ad-soyaddan yaygin kullanici adi kaliplarini tahmin eder (hicbiri tek basina
    ad veya soyad degil - es-isimli baskalariyla karisma riskini azaltir)."""
    parcalar = ad_soyad.translate(_TURKCE_ASCII).lower().split()
    if len(parcalar) < 2:
        return []
    ad, soyad = parcalar[0], "".join(parcalar[1:])
    return [f"{ad}{soyad}", f"{ad}.{soyad}", f"{ad}_{soyad}", f"{ad}-{soyad}", f"{ad[0]}{soyad}", f"{ad}.{soyad[0]}"]


def _serper_ara(kisi: Kisi, alan_kisiti: list[str], kaynak: str = "sosyal") -> list[Kayit]:
    """serper.dev (Google arama proxy'si, kayitta kart istemeden 2500 ucretsiz sorgu) -
    Google CSE'nin TRY billing on-odemesi yuzunden pasif kaldigi durumlarda yedek/alternatif."""
    anahtar = os.getenv("SERPER_API_KEY")
    if not anahtar:
        return []
    import httpx

    sorgu = f'"{kisi.ad_soyad}" (' + " OR ".join(f"site:{d}" for d in alan_kisiti) + ")"
    yanit = httpx.post(
        "https://google.serper.dev/search",
        headers={"X-API-KEY": anahtar},
        json={"q": sorgu, "num": 10},
        timeout=15,
    )
    yanit.raise_for_status()
    return [
        # supheli=True: baslikta isim gecmesi kimlik dogrulamasi degil, ayni isimli baska
        # birinin hesabi da cikabilir - eslesme karari Modul 2'de (ek_bilgi ile) yapilir.
        Kayit(kaynak=kaynak, baslik=r["title"], icerik=r.get("snippet", ""), url=r["link"], supheli=True)
        for r in yanit.json().get("organic", [])
        if _ad_soyad_geciyor_mu(r["title"], kisi.ad_soyad)
    ]


def sosyal_bul(kisi: Kisi) -> list[Kayit]:
    """Kullanici adi verilmeden, sadece ad-soyadla sosyal medya hesabi/bahsi arar.
    Not: ayni isimli farkli kisiler de cikabilir - eslestirme Modul 2'de (ek_bilgi ile) yapilir.
    Her kaynak BAGIMSIZ calisir: biri patlarsa (ornegin Google CSE 403) digerleri yine de
    denenir - art arda toplanirsa ilk hata digerlerinin hic calismasini engellerdi."""
    kayitlar: list[Kayit] = []
    for kaynak_fn in (_google_ara, _serper_ara):
        try:
            kayitlar += kaynak_fn(kisi, alan_kisiti=SOSYAL_ARAMA_ALANLARI)
        except Exception as e:
            print(f"[sosyal_bul] {kaynak_fn.__name__} atlandi: {e}")
    try:
        kayitlar += _tavily_ara(kisi, "general", "sosyal", alan_kisiti=SOSYAL_ARAMA_ALANLARI, supheli=True)
    except Exception as e:
        print(f"[sosyal_bul] tavily atlandi: {e}")
    return kayitlar


def web_ara(kisi: Kisi) -> list[Kayit]:
    kayitlar = _tavily_ara(kisi, "general", "web") + _ek_bilgi_ile_ara(kisi, "general", "web")
    return _benzersiz(kayitlar)


HABER_ARAMA_ALANLARI = [
    "haberler.com", "ensonhaber.com", "ntv.com.tr", "hurriyet.com.tr", "sabah.com.tr",
    "milliyet.com.tr", "sozcu.com.tr", "cumhuriyet.com.tr", "cnnturk.com", "trthaber.com",
    "haberturk.com", "aa.com.tr", "dha.com.tr", "iha.com.tr",
]


def haber_ara(kisi: Kisi) -> list[Kayit]:
    kayitlar = _tavily_ara(kisi, "news", "haber") + _ek_bilgi_ile_ara(kisi, "news", "haber")
    for kaynak_fn in (_google_ara, _serper_ara):
        try:
            kayitlar += kaynak_fn(kisi, alan_kisiti=HABER_ARAMA_ALANLARI, kaynak="haber")
        except Exception as e:  # kota/anahtar sorunu - diger kaynaklarla devam
            print(f"[haber_ara] {kaynak_fn.__name__} atlandi: {e}")
    return _benzersiz(kayitlar)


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


_TARAYICI_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


def _profil_ara(sayfa, platform: str, kullanici_adi: str, supheli: bool = True) -> Kayit | None:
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

    return _kayit_olustur(platform, kullanici_adi, url, aciklama, supheli)


def _profil_ara_http(platform: str, kullanici_adi: str, supheli: bool = True) -> Kayit | None:
    """X için: Playwright'ın headless tarayıcısı X'in bot korumasına çarpıyor,
    düz bir HTTP isteği çarpmıyor (curl ile doğrulandı) — JS render da gerekmiyor."""
    import httpx

    url = PROFIL_URL[platform].format(kullanici_adi=kullanici_adi)
    yanit = httpx.get(url, headers={"User-Agent": _TARAYICI_UA}, timeout=15, follow_redirects=True)

    if yanit.status_code == 404:
        return None  # profil yok — geçerli bir sonuç, hata değil
    if not (200 <= yanit.status_code < 300):
        raise RuntimeError(f"erişilemedi (HTTP {yanit.status_code})")  # engellenme/limit

    eslesme = re.search(r'<meta property="og:description" content="([^"]*)"', yanit.text)
    aciklama = (eslesme.group(1) if eslesme else "").strip()

    return _kayit_olustur(platform, kullanici_adi, url, aciklama, supheli)


def _kayit_olustur(platform: str, kullanici_adi: str, url: str, aciklama: str, supheli: bool = True) -> Kayit | None:
    if platform in ACIKLAMA_SART and not aciklama:
        return None  # bu platformlarda açıklama yoksa profil de yok demektir

    return Kayit(
        kaynak="sosyal",
        baslik=f"{platform}: @{kullanici_adi}",
        icerik=aciklama or "(profil bulundu, açıklama alınamadı)",
        url=url,
        # supheli=False: kullanicinin KENDI verdigi kullanici adi/e-posta ile bulundu (kesin).
        # supheli=True (varsayilan): ad-soyaddan tahmin edilen kullanici adi - baskasina ait olabilir.
        supheli=supheli,
    )


def _playwright_kontrol_grubu(gorevler: list[tuple[str, str, bool]]) -> list[Kayit]:
    """instagram/github gorevlerinden bir grubu TEK bir browser'da sirayla kontrol eder.
    sosyal_tara bunu birden fazla thread'de paralel cagirir (her thread kendi browser'ini acar -
    Playwright'in sync API'si thread'ler arasinda paylasilamaz)."""
    kayitlar: list[Kayit] = []
    if not gorevler:
        return kayitlar
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        baglam = tarayici.new_context(user_agent=_TARAYICI_UA)
        sayfa = baglam.new_page()
        for platform, kullanici_adi, supheli in gorevler:
            try:
                kayit = _profil_ara(sayfa, platform, kullanici_adi, supheli)
            except Exception as e:  # engellenme / zaman aşımı / ağ sorunu — atla
                print(f"[sosyal_tara] {platform}/{kullanici_adi} atlandı: {e}")
                continue
            if kayit:
                kayitlar.append(kayit)
        baglam.close()
        tarayici.close()
    return kayitlar


def _x_kontrol(kullanici_adi: str, supheli: bool = True) -> Kayit | None:
    try:
        return _profil_ara_http("x", kullanici_adi, supheli)
    except Exception as e:  # engellenme / zaman aşımı / ağ sorunu — atla
        print(f"[sosyal_tara] x/{kullanici_adi} atlandı: {e}")
        return None


def sosyal_tara(kisi: Kisi) -> list[Kayit]:
    """Instagram/X/GitHub'da herkese açık profil var mı diye bakar: verilen kullanici adlari +
    ad-soyad ve e-posta'dan tahmin edilen olasi kullanici adlari icin. Ayrica sadece ad-soyadla da
    (Google/Tavily) sosyal medya hesabi/bahsi arar, ve e-postanin 120+ serviste (Holehe) kayitli
    olup olmadigina bakar. Bir kaynak engellerse onu atlar, digerlerine devam eder. Kontroller
    PARALEL calisir (X httpx ile thread-safe; instagram/github icin birkac browser birden
    acilir) - sirayla yapilsa tarama suresi kullanici adi sayisiyla orantili uzardi.
    kisi.kullanici_adlari KENDI verdigi icin kesin (supheli=False); e-posta yerel adi ve
    ad-soyaddan tahmin edilenler sadece olasilik (supheli=True)."""
    verilen = set(kisi.kullanici_adlari)
    eposta_adi = kisi.eposta.split("@")[0] if kisi.eposta else None
    tahmin_havuzu = _kullanici_adi_tahminleri(kisi.ad_soyad) + ([eposta_adi] if eposta_adi else [])
    denenecek_adlar = list(dict.fromkeys(kisi.kullanici_adlari + tahmin_havuzu))
    kayitlar: list[Kayit] = []

    if denenecek_adlar:
        ig_github_gorevler = [(p, ad, ad not in verilen) for ad in denenecek_adlar for p in ("instagram", "github")]
        PARCA_SAYISI = min(4, len(ig_github_gorevler)) or 1
        parcalar = [ig_github_gorevler[i::PARCA_SAYISI] for i in range(PARCA_SAYISI)]

        with concurrent.futures.ThreadPoolExecutor(max_workers=PARCA_SAYISI + len(denenecek_adlar)) as havuz:
            pw_gelecekleri = [havuz.submit(_playwright_kontrol_grubu, parca) for parca in parcalar if parca]
            x_gelecekleri = [havuz.submit(_x_kontrol, ad, ad not in verilen) for ad in denenecek_adlar]

            for gelecek in pw_gelecekleri:
                kayitlar += gelecek.result()
            for gelecek in x_gelecekleri:
                kayit = gelecek.result()
                if kayit:
                    kayitlar.append(kayit)

    try:
        kayitlar += sosyal_bul(kisi)
    except Exception as e:  # Tavily erisilemedi - dogrudan profil sonuclariyla devam
        print(f"[sosyal_tara] isimle kesif atlandi: {e}")

    kayitlar += hesap_bul(kisi)  # holehe - kendi icinde hata yutuyor, hic raise etmez

    gorulen_url: set[str] = set()
    benzersiz = []
    for k in kayitlar:
        if k.url in gorulen_url:
            continue
        gorulen_url.add(k.url)
        benzersiz.append(k)
    return benzersiz


def _holehe_calistir(eposta: str) -> list[dict]:
    """Holehe'nin butun site modullerini (120+ servis) TEK bir e-posta icin calistirir.
    holehe.core.maincore() CLI'ya ozel (argparse + kendi kendini pip upgrade eder) oldugundan
    onun yerine ayni ic fonksiyonlari (import_submodules/get_functions/launch_module) dogrudan
    kullaniyoruz."""
    import trio
    import httpx
    from holehe.core import get_functions, import_submodules, launch_module

    async def _gorev() -> list[dict]:
        websites = get_functions(import_submodules("holehe.modules"))
        out: list[dict] = []
        async with httpx.AsyncClient(timeout=10) as client:
            async with trio.open_nursery() as nursery:
                for website in websites:
                    nursery.start_soon(launch_module, website, eposta, client, out)
        return out

    return trio.run(_gorev)


def hesap_bul(kisi: Kisi) -> list[Kayit]:
    """Holehe (acik kaynak, ucretsiz) - kisi.eposta'nin 120+ serviste (Instagram, GitHub,
    Spotify, Amazon...) kayitli olup olmadigini sitelerin kendi 'sifremi unuttum'
    mekanizmasina sorarak kontrol eder. Kullanici adi TAHMIN ETMEZ, dogrudan dogrulanmis
    e-postaya sordugu icin supheli=False (kesin) - _kullanici_adi_tahminleri'ndeki gibi
    baskasinin hesabini bulma riski yok."""
    if not kisi.eposta:
        return []
    try:
        sonuclar = _holehe_calistir(kisi.eposta)
    except Exception as e:  # holehe kurulu degil / trio hatasi - atla
        print(f"[hesap_bul] holehe calistirilamadi: {e}")
        return []

    return [
        Kayit(
            kaynak="sosyal",
            baslik=f"Kayıtlı hesap: {s['domain']}",
            icerik=f"{kisi.eposta} e-postası {s['domain']} sitesinde kayıtlı.",
            url=f"https://{s['domain']}",
            supheli=False,
        )
        for s in sonuclar
        if s.get("exists") and not s.get("rateLimit")
    ]


def sizinti_kontrol(kisi: Kisi) -> list[Kayit]:
    """Have I Been Pwned - e-posta hangi veri sizintilarinda gecmis diye bakar
    (API anahtari ucretli: haveibeenpwned.com/API/Key). E-posta giris akisinda
    zaten dogrulandigindan bu kayitlar supheli=False - es-isimli baskasina ait olamaz."""
    anahtar = os.getenv("HIBP_API_KEY")
    if not anahtar or not kisi.eposta:
        return []
    import httpx

    yanit = httpx.get(
        f"https://haveibeenpwned.com/api/v3/breachedaccount/{kisi.eposta}",
        headers={"hibp-api-key": anahtar, "user-agent": "dijital-amel-defteri"},
        timeout=15,
    )
    if yanit.status_code == 404:
        return []  # sizinti yok — gecerli bir sonuc, hata degil
    yanit.raise_for_status()
    return [
        Kayit(
            kaynak="sizinti",
            baslik=f"Veri sızıntısı: {b['Title']}",
            icerik=re.sub(r"<[^>]+>", "", b.get("Description", "")).strip()
            or f"{b['Name']} sızıntısında bulundu.",
            url="https://haveibeenpwned.com/PwnedWebsites",
            tarih=date.fromisoformat(b["BreachDate"]) if b.get("BreachDate") else None,
            supheli=False,
        )
        for b in yanit.json()
    ]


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
        # supheli=True: LLM ayni isimli baska birini anlatiyor olabilir
        kayitlar.append(Kayit(kaynak="llm", baslik=f"{s}: {kisi.ad_soyad} kimdir?", icerik=cevap, supheli=True))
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
