from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI  # noqa: E402
from sqlmodel import Session  # noqa: E402

from backend.db import get_session, init_db  # noqa: E402
from backend.models import Kisi, Kullanici, Tarama  # noqa: E402
from backend.modules.defter import defter_cikar  # noqa: E402
from backend.modules.tarayici import tara  # noqa: E402
from backend.modules.tovbe import tovbe_et  # noqa: E402

app = FastAPI(title="Dijital Amel Defteri")
init_db()


@app.post("/defter")
def defter(kisi: Kisi, session: Session = Depends(get_session)):
    # TODO: sahiplik doğrulaması (etik şartı) — e-posta doğrulama eklenecek
    kullanici = Kullanici(eposta=kisi.eposta, ad_soyad=kisi.ad_soyad, kullanici_adlari=kisi.kullanici_adlari)
    session.add(kullanici)
    session.commit()

    tarama = Tarama(kullanici_id=kullanici.id, durum="calisiyor")
    session.add(tarama)
    session.commit()

    try:
        sonuc = defter_cikar(tara(kisi), kisi.ad_soyad)
        for kayit in sonuc["kayitlar"]:
            kayit.tarama_id = tarama.id
            session.add(kayit)
        session.commit()

        oneriler = tovbe_et(sonuc["kayitlar"])
        for oneri in oneriler:
            session.add(oneri)
        session.commit()
    except Exception:
        tarama.durum = "hata"
        session.add(tarama)
        session.commit()
        raise

    tarama.durum = "bitti"
    tarama.risk_skoru = sonuc["risk_skoru"]
    session.add(tarama)
    session.commit()

    return {"tarama_id": tarama.id, "kayitlar": sonuc["kayitlar"], "risk_skoru": sonuc["risk_skoru"], "tovbe": oneriler}
