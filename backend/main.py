from dotenv import load_dotenv

load_dotenv()

from fastapi import BackgroundTasks, Cookie, Depends, FastAPI, HTTPException, Response  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

from backend.db import engine, get_session, init_db  # noqa: E402
from backend.models import DogrulaIstek, GirisIstek, Kayit, Kisi, Kullanici, Tarama, TovbeOnerisi  # noqa: E402
from backend.modules import kimlik  # noqa: E402
from backend.modules.defter import defter_cikar  # noqa: E402
from backend.modules.tarayici import tara_ilerlemeli  # noqa: E402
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


def _tarama_calistir(tarama_id: int, kisi: Kisi) -> None:
    """BackgroundTasks ile çalışır — istek bitmiş olacağından kendi DB oturumunu açar."""
    with Session(engine, expire_on_commit=False) as session:
        tarama = session.get(Tarama, tarama_id)
        tarama.durum = "calisiyor"
        session.add(tarama)
        session.commit()

        tum_kayitlar: list[Kayit] = []
        hatalar: list[str] = []
        for asama, kayitlar, hata in tara_ilerlemeli(kisi):
            tarama.asama = asama
            session.add(tarama)
            session.commit()
            if hata:
                hatalar.append(f"{asama}: {hata}")
            else:
                tum_kayitlar += kayitlar

        try:
            sonuc = defter_cikar(tum_kayitlar, kisi.ad_soyad)
            for kayit in sonuc["kayitlar"]:
                kayit.tarama_id = tarama.id
                session.add(kayit)
            session.commit()

            oneriler = tovbe_et(sonuc["kayitlar"])
            for oneri in oneriler:
                session.add(oneri)
            session.commit()

            tarama.risk_skoru = sonuc["risk_skoru"]
            tarama.durum = "bitti"
        except Exception as e:
            hatalar.append(f"analiz: {e}")
            tarama.durum = "hata"

        tarama.asama = None
        tarama.hatalar = hatalar
        session.add(tarama)
        session.commit()


@app.post("/tarama")
def tarama_baslat(
    kisi: Kisi,
    arka_plan: BackgroundTasks,
    session: Session = Depends(get_session),
    eposta: str = Depends(gecerli_eposta),
):
    if kisi.eposta != eposta:
        raise HTTPException(403, "sadece dogruladigin kendi epostan icin tarama yapabilirsin")

    kullanici = Kullanici(eposta=kisi.eposta, ad_soyad=kisi.ad_soyad, kullanici_adlari=kisi.kullanici_adlari)
    session.add(kullanici)
    session.commit()

    tarama = Tarama(kullanici_id=kullanici.id, durum="bekliyor")
    session.add(tarama)
    session.commit()

    arka_plan.add_task(_tarama_calistir, tarama.id, kisi)
    return {"tarama_id": tarama.id, "durum": tarama.durum}


@app.get("/tarama/{tarama_id}")
def tarama_durumu(tarama_id: int, session: Session = Depends(get_session), eposta: str = Depends(gecerli_eposta)):
    tarama = session.get(Tarama, tarama_id)
    if tarama is None:
        raise HTTPException(404, "tarama bulunamadi")

    kullanici = session.get(Kullanici, tarama.kullanici_id)
    if kullanici is None or kullanici.eposta != eposta:
        raise HTTPException(403, "bu tarama sana ait degil")

    kayitlar = session.exec(select(Kayit).where(Kayit.tarama_id == tarama_id)).all()
    kayit_idleri = [k.id for k in kayitlar]
    oneriler = (
        session.exec(select(TovbeOnerisi).where(TovbeOnerisi.kayit_id.in_(kayit_idleri))).all()
        if kayit_idleri
        else []
    )

    return {
        "tarama_id": tarama.id,
        "durum": tarama.durum,
        "asama": tarama.asama,
        "hatalar": tarama.hatalar,
        "risk_skoru": tarama.risk_skoru,
        "kayitlar": kayitlar,
        "tovbe": oneriler,
    }
