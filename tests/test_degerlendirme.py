import json

from sqlmodel import Session

from backend.db import engine
from backend.degerlendirme import hesapla, pilot_ekle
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


def test_pilot_ekle_itiraz_edilen_kaydi_ekler(tmp_path):
    with Session(engine) as session:
        k = Kayit(kaynak="web", baslik="itiraz edilen", icerik="x", itiraz_edildi=True)
        session.add(k)
        session.commit()
        kayit_id = k.id

    dosya = tmp_path / "pilot.json"
    dosya.write_text(json.dumps({"kayitlar": []}), encoding="utf-8")

    eklenen = pilot_ekle(str(dosya))
    assert eklenen >= 1

    veri = json.loads(dosya.read_text(encoding="utf-8"))
    yeni = next(e for e in veri["kayitlar"] if e["kayit_id"] == kayit_id)
    assert yeni["dogruluk"] is None and yeni["baslik"] == "itiraz edilen"

    # ayni kayit tekrar calistirinca tekrar eklenmez
    assert pilot_ekle(str(dosya)) == 0
