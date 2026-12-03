from backend.models import Kayit
from backend.modules import defter
from backend.modules.defter import _ek_bilgi_sinyali, risk_skoru


def test_tek_kaydin_etiketleme_hatasi_digerlerini_dusurmez(monkeypatch):
    """Gercek bug: bir kaydin LLM/JSON hatasi tum taramayi 'hata' durumuna dusuruyordu."""
    iyi = Kayit(kaynak="web", baslik="iyi", icerik="normal icerik")
    kotu = Kayit(kaynak="web", baslik="kotu", icerik="bozuk LLM cevabi")

    def sahte_sor_json(prompt):
        if "bozuk" in prompt:
            raise ValueError("LLM nesne yerine list dondurdu")
        return {"duygu": "notr", "dogruluk": "dogru", "risk": "yok"}

    monkeypatch.setattr(defter, "sor_json", sahte_sor_json)
    sonuc = defter.defter_cikar([iyi, kotu], ad="Test Kisi")

    assert len(sonuc["kayitlar"]) == 2
    etiketli_olan = next(k for k in sonuc["kayitlar"] if k.baslik == "iyi")
    etiketlenemeyen = next(k for k in sonuc["kayitlar"] if k.baslik == "kotu")
    assert etiketli_olan.duygu == "notr"
    assert etiketlenemeyen.duygu is None


def test_eslesme_guvenine_gore_siralanir(monkeypatch):
    """yuksek -> belirsiz -> dusuk sirasinda gelmeli, dusuk hep en sonda olmali."""
    zayif = Kayit(kaynak="web", baslik="zayif", icerik="dusuk")
    guclu = Kayit(kaynak="web", baslik="guclu", icerik="yuksek")
    orta = Kayit(kaynak="web", baslik="orta", icerik="belirsiz")

    def sahte_sor_json(prompt):
        # PROMPT sablonunun kendisi "yuksek/dusuk/belirsiz" kelimelerini talimat olarak
        # icerdigi icin icerik, promptun EN SONUNDAKI kayit metnine bakarak ayirt edilmeli
        icerik = prompt.rsplit("Kayıt:\n", 1)[-1].strip()
        return {"eslesme": icerik}

    monkeypatch.setattr(defter, "sor_json", sahte_sor_json)
    sonuc = defter.defter_cikar([zayif, guclu, orta], ad="Test Kisi")

    assert [k.baslik for k in sonuc["kayitlar"]] == ["guclu", "orta", "zayif"]


def test_risk_skoru_dusuk_eslesmeli_kaydi_saymaz():
    """Gercek bug: eslesme='dusuk' (muhtemelen baskasina ait) kayit da skora giriyordu -
    baskasinin icerigi kullanicinin riskini sisiyordu."""
    kendisi = Kayit(kaynak="web", baslik="a", icerik="", risk="veri_ifsasi", eslesme="yuksek")
    baskasi = Kayit(kaynak="web", baslik="b", icerik="", risk="veri_ifsasi", eslesme="dusuk")

    assert risk_skoru([kendisi]) == 100
    assert risk_skoru([kendisi, baskasi]) == 100  # baskasinin yuksek riski skoru degistirmemeli
    assert risk_skoru([baskasi]) == 0  # sadece baskasina ait kayit varsa skor 0


def test_ek_bilgi_sinyali_icerikte_gecen_kelimeyi_bulur():
    assert _ek_bilgi_sinyali(None, "herhangi bir icerik") == "(ek bilgi verilmedi)"
    assert "gecmiyor" in _ek_bilgi_sinyali("Ankara muhendis", "ilgisiz bir metin")
    sinyal = _ek_bilgi_sinyali("Ankara muhendis", "Ankara'da yasayan bir yazilimci")
    assert "ankara" in sinyal and "gecmiyor" not in sinyal
