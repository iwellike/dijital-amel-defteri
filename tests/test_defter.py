from backend.models import Kayit
from backend.modules import defter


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
