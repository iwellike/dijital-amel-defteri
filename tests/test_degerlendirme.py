from backend.degerlendirme import hesapla
from backend.models import Kayit


def test_precision_recall_ve_eksik_etiket():
    kayitlar_by_id = {
        1: Kayit(id=1, kaynak="web", baslik="a", icerik="", dogruluk="dogru"),
        2: Kayit(id=2, kaynak="web", baslik="b", icerik="", dogruluk="yanlis"),
        3: Kayit(id=3, kaynak="web", baslik="c", icerik="", dogruluk="dogru"),
    }
    dogru_etiketler = [
        {"kayit_id": 1, "dogruluk": "dogru"},   # tp
        {"kayit_id": 2, "dogruluk": "dogru"},   # modelin "yanlis" dedigi, gercekte "dogru" -> fn(dogru)+fp(yanlis)
        {"kayit_id": 3, "dogruluk": None},      # etiketlenmemis, sayilmaz
    ]

    sonuc = hesapla(dogru_etiketler, kayitlar_by_id)
    dogruluk = sonuc["dogruluk"]

    assert dogruluk["n"] == 2
    assert dogruluk["dogruluk_orani"] == 0.5
    assert dogruluk["siniflar"]["dogru"]["recall"] == 0.5
    assert dogruluk["siniflar"]["dogru"]["precision"] == 1.0
    assert dogruluk["siniflar"]["yanlis"]["precision"] == 0.0
