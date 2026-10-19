from unittest.mock import patch

from backend.models import Kayit
from backend.modules.defter import etiketle


def test_llm_json_allowlistten_gecmeyen_degerler_reddedilir():
    """LLM'in dondurdugu JSON dogrudan guvenilmez: gecersiz/zararli degerler ve
    beklenmeyen ekstra alanlar Kayit'e hic yazilmamali (prompt injection -> XSS zinciri)."""
    kayit = Kayit(kaynak="web", baslik="test", icerik="test")
    kotu_json = {
        "duygu": "<img src=x onerror=alert(1)>",
        "risk": "veri_ifsasi",
        "ekstra_alan": "zararli",
    }
    with patch("backend.modules.defter.sor_json", return_value=kotu_json):
        sonuc = etiketle(kayit, "Test")

    assert sonuc.duygu is None  # gecersiz deger kabul edilmedi
    assert sonuc.risk == "veri_ifsasi"  # gecerli deger kabul edildi
    assert not hasattr(sonuc, "ekstra_alan")  # beklenmeyen alan hic yazilmadi
