from dotenv import load_dotenv

load_dotenv()

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response  # noqa: E402
from sqlmodel import Session  # noqa: E402

from backend.db import get_session, init_db  # noqa: E402
from backend.models import DogrulaIstek, GirisIstek, Kisi, Kullanici, Tarama  # noqa: E402
from backend.modules import kimlik  # noqa: E402
from backend.modules.defter import defter_cikar  # noqa: E402
from backend.modules.tarayici import tara  # noqa: E402
from backend.modules.tovbe import tovbe_et  # noqa: E402

app = FastAPI(title="Dijital Amel Defteri")
init_db()


@app.post("/giris")
def giris(istek: GirisIstek, session: Session = Depends(get_session)):
    kimlik.giris_baslat(istek.eposta, session)
    return {"detay": "kod gonderildi"}


@app.post("/dogrula")
def dogrula(istek: DogrulaIstek, yanit: Response, session: Session = Depends(get_session)):
    try:
        token = kimlik.kod_dogrula(istek.eposta, istek.kod, session)
    except ValueError as e:
        raise HTTPException(400, str(e))
    yanit.set_cookie(
        "oturum", token, httponly=True, samesite="lax",
        max_age=int(kimlik.OTURUM_GECERLILIK.total_seconds()),
    )
    return {"detay": "dogrulandi"}


def gecerli_eposta(oturum: str | None = Cookie(default=None), session: Session = Depends(get_session)) -> str:
    eposta = kimlik.oturum_eposta(oturum, session) if oturum else None
    if eposta is None:
        raise HTTPException(401, "giris yapilmamis veya oturum gecersiz")
    return eposta


@app.post("/defter")
def defter(kisi: Kisi, session: Session = Depends(get_session), eposta: str = Depends(gecerli_eposta)):
    if kisi.eposta != eposta:
        raise HTTPException(403, "sadece dogruladigin kendi epostan icin tarama yapabilirsin")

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
