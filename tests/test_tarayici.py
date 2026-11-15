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
