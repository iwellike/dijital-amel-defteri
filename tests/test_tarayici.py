import httpx

from backend.models import Kisi
from backend.modules import tarayici


def test_turkce_buyuk_i_harfi_dogru_kuculur():
    """Gercek bug: str.casefold() 'TIKIR' -> 'tikir' yapiyordu (dotted i), oysa 'Tıkır'
    (dotless ı) ile eslesmesi gerekiyordu - gecerli buyuk-harfli sonuclar yanlislikla eleniyordu."""
    assert tarayici._ad_soyad_geciyor_mu("MELİKE TIKIR: life, work and achievements", "Melike Tıkır")


def test_tavily_alakasiz_es_isimli_kisileri_eler(monkeypatch):
    """Gercek bug: Tavily '\"Melike Tikir\"' sorgusuna ragmen sadece 'Melike' gecen
    tamamen alakasiz kisileri de donduruyordu (anlamsal arama, tam ifade degil)."""
    monkeypatch.setenv("TAVILY_API_KEY", "sahte-anahtar")

    class SahteClient:
        def __init__(self, _anahtar):
            pass

        def search(self, _sorgu, topic, max_results):
            return {"results": [
                {"title": "Melike Tıkır (meliketikir012) - Profile | Pinterest", "content": "...", "url": "https://a"},
                {"title": "Melike Aksu Çağlar", "content": "Liked: Renklerden ilham aldık", "url": "https://b"},
                {"title": "Melike U", "content": "Liked: Yabancı Diller Öğrenci Topluluğu", "url": "https://c"},
            ]}

    monkeypatch.setattr("tavily.TavilyClient", SahteClient)
    kisi = Kisi(ad_soyad="Melike Tıkır")
    kayitlar = tarayici.web_ara(kisi)

    assert len(kayitlar) == 1
    assert "Pinterest" in kayitlar[0].baslik


class _SahteYanit:
    def __init__(self, status_code: int, text: str = ""):
        self.status_code = status_code
        self.text = text


def test_x_profil_yok_404_donerse_none(monkeypatch):
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _SahteYanit(404))
    assert tarayici._profil_ara_http("x", "olmayan_kullanici") is None


def test_x_profil_var_bio_ile_kayit_doner(monkeypatch):
    html = '<meta property="og:description" content="Gercek bio metni"/>'
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _SahteYanit(200, html))
    kayit = tarayici._profil_ara_http("x", "gercek_kullanici")
    assert kayit is not None
    assert kayit.icerik == "Gercek bio metni"


def test_x_profil_200_ama_bio_yoksa_yok_sayilir(monkeypatch):
    """ACIKLAMA_SART: X'te 200 dönüp bio etiketi olmaması da 'profil yok' demek."""
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _SahteYanit(200, "<html></html>"))
    assert tarayici._profil_ara_http("x", "bos_sayfa") is None


def test_kullanici_adi_tahminleri_iki_parcali_isimden_uretir():
    tahminler = tarayici._kullanici_adi_tahminleri("Melike Tıkır")
    assert "melikatikir" not in tahminler  # turkce karakterler dogru cevrilmeli
    assert "melike.tikir" in tahminler
    assert "melike_tikir" in tahminler
    assert all(" " not in t for t in tahminler)


def test_kullanici_adi_tahminleri_tek_kelimelik_isimde_bos_doner():
    assert tarayici._kullanici_adi_tahminleri("Melike") == []


class _SahteGoogleYanit:
    def __init__(self, veri):
        self._veri = veri

    def raise_for_status(self):
        pass

    def json(self):
        return self._veri


def test_google_arama_alakasiz_kisileri_eler(monkeypatch):
    monkeypatch.setenv("GOOGLE_API_KEY", "sahte")
    monkeypatch.setenv("GOOGLE_CSE_ID", "sahte-cx")
    veri = {"items": [
        {"title": "Melike Tıkır (@meliketikir) • Instagram", "snippet": "profil", "link": "https://instagram.com/meliketikir"},
        {"title": "Melike Aksu Çağlar", "snippet": "baska biri", "link": "https://instagram.com/baskasi"},
    ]}
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _SahteGoogleYanit(veri))
    kisi = Kisi(ad_soyad="Melike Tıkır")
    kayitlar = tarayici._google_ara(kisi, alan_kisiti=["instagram.com"])
    assert len(kayitlar) == 1
    assert kayitlar[0].url == "https://instagram.com/meliketikir"


def test_google_anahtari_yoksa_bos_doner(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_CSE_ID", raising=False)
    kisi = Kisi(ad_soyad="Melike Tıkır")
    assert tarayici._google_ara(kisi, alan_kisiti=["instagram.com"]) == []


def test_serper_arama_alakasiz_kisileri_eler(monkeypatch):
    monkeypatch.setenv("SERPER_API_KEY", "sahte")
    veri = {"organic": [
        {"title": "Melike Tıkır (@meliketikir) • Instagram", "snippet": "profil", "link": "https://instagram.com/meliketikir"},
        {"title": "Melike Aksu Çağlar", "snippet": "baska biri", "link": "https://instagram.com/baskasi"},
    ]}
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _SahteGoogleYanit(veri))
    kisi = Kisi(ad_soyad="Melike Tıkır")
    kayitlar = tarayici._serper_ara(kisi, alan_kisiti=["instagram.com"])
    assert len(kayitlar) == 1
    assert kayitlar[0].url == "https://instagram.com/meliketikir"


def test_serper_anahtari_yoksa_bos_doner(monkeypatch):
    monkeypatch.delenv("SERPER_API_KEY", raising=False)
    kisi = Kisi(ad_soyad="Melike Tıkır")
    assert tarayici._serper_ara(kisi, alan_kisiti=["instagram.com"]) == []


def test_verilen_kullanici_adiyla_bulunan_kayit_supheli_degil():
    """Kullanicinin KENDI verdigi kullanici adiyla bulunan profil kesin sayilmali (supheli=False)."""
    kayit = tarayici._kayit_olustur("github", "gercek_ad", "https://github.com/gercek_ad", "bio", supheli=False)
    assert kayit.supheli is False


def test_tahmin_edilen_kullanici_adiyla_bulunan_kayit_supheli():
    """Ad-soyaddan tahmin edilen kullanici adiyla bulunan profil baskasina ait olabilir (supheli=True)."""
    kayit = tarayici._kayit_olustur("github", "tahmin_ad", "https://github.com/tahmin_ad", "bio", supheli=True)
    assert kayit.supheli is True


def test_eposta_yerel_adi_kullanici_adi_tahminine_eklenir(monkeypatch):
    """kisi.eposta verilmisse @ oncesi kisim da denenecek kullanici adlarina girmeli."""
    yakalanan_gorevler = []

    def sahte_havuz_calistir(gorevler):
        yakalanan_gorevler.extend(gorevler)
        return []

    monkeypatch.setattr(tarayici, "_playwright_kontrol_grubu", sahte_havuz_calistir)
    monkeypatch.setattr(tarayici, "_x_kontrol", lambda ad, supheli=True: None)
    monkeypatch.setattr(tarayici, "sosyal_bul", lambda kisi: [])

    kisi = Kisi(ad_soyad="Zz Yy", eposta="ozel_kullanici_adi@example.com")
    tarayici.sosyal_tara(kisi)

    denenen_adlar = {ad for _, ad, _ in yakalanan_gorevler}
    assert "ozel_kullanici_adi" in denenen_adlar


def test_hesap_bul_eposta_yoksa_bos_doner():
    kisi = Kisi(ad_soyad="Melike Tıkır")
    assert tarayici.hesap_bul(kisi) == []


def test_hesap_bul_var_olan_hesaplari_supheli_olmadan_doner(monkeypatch):
    sahte_sonuclar = [
        {"name": "instagram", "domain": "instagram.com", "exists": True, "rateLimit": False},
        {"name": "ebay", "domain": "ebay.com", "exists": False, "rateLimit": False},
        {"name": "yahoo", "domain": "yahoo.com", "exists": False, "rateLimit": True},
    ]
    monkeypatch.setattr(tarayici, "_holehe_calistir", lambda eposta: sahte_sonuclar)
    kisi = Kisi(ad_soyad="Melike Tıkır", eposta="test@example.com")

    kayitlar = tarayici.hesap_bul(kisi)

    assert len(kayitlar) == 1
    assert kayitlar[0].supheli is False
    assert "instagram.com" in kayitlar[0].baslik


def test_hesap_bul_holehe_patlarsa_bos_doner(monkeypatch):
    def patla(eposta):
        raise RuntimeError("baglanti hatasi")

    monkeypatch.setattr(tarayici, "_holehe_calistir", patla)
    kisi = Kisi(ad_soyad="Melike Tıkır", eposta="test@example.com")
    assert tarayici.hesap_bul(kisi) == []


def test_sizinti_anahtari_yoksa_bos_doner(monkeypatch):
    monkeypatch.delenv("HIBP_API_KEY", raising=False)
    kisi = Kisi(ad_soyad="Melike Tıkır", eposta="test@example.com")
    assert tarayici.sizinti_kontrol(kisi) == []


def test_sizinti_404_temiz_demek(monkeypatch):
    monkeypatch.setenv("HIBP_API_KEY", "sahte")
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _SahteYanit(404))
    kisi = Kisi(ad_soyad="Melike Tıkır", eposta="temiz@example.com")
    assert tarayici.sizinti_kontrol(kisi) == []


def test_sizinti_bulunursa_supheli_degil_kayit_doner(monkeypatch):
    """E-posta zaten dogrulanmis oldugundan (giris akisi) sizinti kaydi supheli=False olmali."""

    class _SahteSizintiYanit:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return [{"Name": "ExampleBreach", "Title": "Example Breach",
                      "Description": "Bir <em>aciklama</em>.", "BreachDate": "2019-01-01"}]

    monkeypatch.setenv("HIBP_API_KEY", "sahte")
    monkeypatch.setattr(httpx, "get", lambda *a, **k: _SahteSizintiYanit())
    kisi = Kisi(ad_soyad="Melike Tıkır", eposta="sizmis@example.com")

    kayitlar = tarayici.sizinti_kontrol(kisi)

    assert len(kayitlar) == 1
    assert kayitlar[0].supheli is False
    assert "Example Breach" in kayitlar[0].baslik
    assert "<em>" not in kayitlar[0].icerik
