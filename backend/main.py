import json
import os
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv

load_dotenv()

from fastapi import BackgroundTasks, Cookie, Depends, FastAPI, HTTPException, Response  # noqa: E402
from fastapi.responses import FileResponse, RedirectResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from sqlmodel import Session, select  # noqa: E402

from backend.db import engine, get_session, init_db  # noqa: E402
from backend.models import (  # noqa: E402
    DogrulaIstek,
    GirisIstek,
    Kayit,
    KayitItirazIstek,
    Kisi,
    Kullanici,
    Tarama,
    TovbeDurumIstek,
    TovbeOnerisi,
)
from backend.degerlendirme import hesapla as degerlendirme_hesapla  # noqa: E402
from backend.modules import kimlik  # noqa: E402
from backend.modules.defter import defter_cikar  # noqa: E402
from backend.modules.defter import risk_skoru as hesapla_risk_skoru  # noqa: E402
from backend.modules.tarayici import tara_ilerlemeli  # noqa: E402
from backend.modules.tovbe import tovbe_et  # noqa: E402

app = FastAPI(title="Dijital Amel Defteri")
init_db()

TARAMA_BEKLEME = timedelta(minutes=5)  # kullanici basina ardisik tarama sinirlamasi (API kotasi/maliyeti)


def _ayni_isim(a: str, b: str) -> bool:
    return a.strip().casefold() == b.strip().casefold()


@app.get("/universiteler")
def universiteler():
    # Il -> universite -> bolum verisi (YOK Atlas kaynakli, kaynak: github.com/UmutSimsek22/whichuni).
    # Giris gerektirmez - herkese acik referans veri, kimlikle ilgisi yok.
    return FileResponse("backend/data/universiteler.json", media_type="application/json")




@app.post("/giris")
def giris(istek: GirisIstek, yanit: Response, session: Session = Depends(get_session)):
    token = kimlik.admin_oturum_ac(istek.eposta, session)
    if token:
        yanit.set_cookie(
            "oturum", token, httponly=True, samesite="lax",
            max_age=int(kimlik.OTURUM_GECERLILIK.total_seconds()),
        )
        return {"detay": "dogrulandi"}
    try:
        kimlik.giris_baslat(istek.eposta, session)
    except ValueError as e:
        raise HTTPException(429, str(e))
    return {"detay": "kod gonderildi"}


@app.get("/oto-giris")
def oto_giris(anahtar: str, session: Session = Depends(get_session)):
    # ponytail: demo kolayligi icin gizli-link bypass - sadece anahtar dogruysa calisir,
    # ADMIN_EPOSTA'yi herkese acmaz. Sergi sonrasi OTO_GIRIS_ANAHTARI env'ini kaldirarak kapatilabilir.
    beklenen = os.getenv("OTO_GIRIS_ANAHTARI")
    if not beklenen or anahtar != beklenen:
        raise HTTPException(404)
    token = kimlik.admin_oturum_ac(os.getenv("ADMIN_EPOSTA"), session)
    if not token:
        raise HTTPException(404)
    yanit = RedirectResponse(url="/#/profil")
    yanit.set_cookie(
        "oturum", token, httponly=True, samesite="lax",
        max_age=int(kimlik.OTURUM_GECERLILIK.total_seconds()),
    )
    return yanit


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
    # ponytail: demo icin eposta/OTP dogrulamasi gecici kapatildi - sergi oncesi
    # eski haline (asagidaki yorumlu blok) geri donulecek.
    return os.getenv("ADMIN_EPOSTA") or "demo@local"
    # eposta = kimlik.oturum_eposta(oturum, session) if oturum else None
    # if eposta is None:
    #     raise HTTPException(401, "giris yapilmamis veya oturum gecersiz")
    # return eposta


@app.get("/degerlendirme")
def degerlendirme_sonucu(session: Session = Depends(get_session), eposta: str = Depends(gecerli_eposta)):
    # Pilot kumedeki kayitlar baska kullanicilarin taramalarina ait olabilir - sadece admin gorur.
    if eposta != os.getenv("ADMIN_EPOSTA"):
        raise HTTPException(403, "bu rapor sadece admin icin")
    yol = "degerlendirme_seti.json"
    if not os.path.exists(yol):
        return {"alanlar": {}}
    with open(yol, encoding="utf-8") as f:
        dogru_etiketler = json.load(f)["kayitlar"]
    idler = [e["kayit_id"] for e in dogru_etiketler]
    kayitlar = session.exec(select(Kayit).where(Kayit.id.in_(idler))).all() if idler else []
    kayitlar_by_id = {k.id: k for k in kayitlar}
    return {"alanlar": degerlendirme_hesapla(dogru_etiketler, kayitlar_by_id)}


@app.get("/ben")
def ben(eposta: str = Depends(gecerli_eposta)):
    return {"eposta": eposta}


@app.post("/cikis")
def cikis(yanit: Response, oturum: str | None = Cookie(default=None), session: Session = Depends(get_session)):
    if oturum:
        kimlik.oturum_sil(oturum, session)
    yanit.delete_cookie("oturum")
    return {"detay": "cikis yapildi"}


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
            sonuc = defter_cikar(tum_kayitlar, kisi.ad_soyad, kisi.ek_bilgi)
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
    if not (kisi.ek_bilgi or "").strip():
        # Ek bilgisiz tarama, ayni/benzer isimli baskalarindan ayirt edilemiyor
        # (bkz. defter.py etiketle) - LLM'e verecek hicbir ayirt edici sinyal olmuyor.
        raise HTTPException(400, "ek bilgi gerekli - seni ayni isimli baskalarindan ayirt eder (sehir, meslek, okul...)")

    is_admin = eposta == os.getenv("ADMIN_EPOSTA")
    # Eposta sahipligi dogrulanmis olsa da ad-soyad'i epostaya baglamak gerekiyor: yoksa kendi
    # epostanla baskasinin adina tarama baslatip (HIBP/Holehe/eposta-tahmini gibi) KENDI eposta
    # sinyallerinin baskasinin raporunda cikmasina sebep olabilirsin. Ayni epostayla AD_LIMIT
    # kadar farkli isim denenebilir (ayni kisi farkli yazim/kullanici denemek isteyebilir) -
    # sinirsiz degil, kotuye kullanimi (baskalarinin raporunu toplama) engeller.
    AD_LIMIT = 3
    mevcut_kullanicilar = session.exec(select(Kullanici).where(Kullanici.eposta == eposta)).all()
    kullanici = next((k for k in mevcut_kullanicilar if _ayni_isim(k.ad_soyad, kisi.ad_soyad)), None)

    if kullanici is None:
        if not is_admin and len(mevcut_kullanicilar) >= AD_LIMIT:
            raise HTTPException(
                403,
                f"bu epostayla en fazla {AD_LIMIT} farkli isim denenebilir - lutfen sik kullanma",
            )
        kullanici = Kullanici(eposta=kisi.eposta, ad_soyad=kisi.ad_soyad, kullanici_adlari=kisi.kullanici_adlari)
        session.add(kullanici)
        session.commit()
    else:
        kullanici.kullanici_adlari = kisi.kullanici_adlari
        session.add(kullanici)
        session.commit()

    if not is_admin:
        kullanici_idleri = [k.id for k in mevcut_kullanicilar] + [kullanici.id]
        son_tarama = session.exec(
            select(Tarama).where(Tarama.kullanici_id.in_(kullanici_idleri)).order_by(Tarama.tarih.desc())
        ).first()
        if son_tarama and datetime.now(timezone.utc) - son_tarama.tarih < TARAMA_BEKLEME:
            raise HTTPException(
                429,
                f"cok sik tarama baslatildi, {int(TARAMA_BEKLEME.total_seconds() // 60)} dakika sonra tekrar dene - lutfen sik kullanma",
            )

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

    cozulen_kayit_idleri = {o.kayit_id for o in oneriler if o.durum == "yapildi"}
    kalan_kayitlar = [k for k in kayitlar if k.id not in cozulen_kayit_idleri]

    return {
        "tarama_id": tarama.id,
        "durum": tarama.durum,
        "asama": tarama.asama,
        "hatalar": tarama.hatalar,
        "risk_skoru": tarama.risk_skoru,
        "risk_skoru_tovbe_sonrasi": hesapla_risk_skoru(kalan_kayitlar),
        "kayitlar": kayitlar,
        "tovbe": oneriler,
    }


@app.get("/tarama")
def tarama_listesi(session: Session = Depends(get_session), eposta: str = Depends(gecerli_eposta)):
    kullanici_idleri = [k.id for k in session.exec(select(Kullanici).where(Kullanici.eposta == eposta)).all()]
    if not kullanici_idleri:
        return []

    taramalar = session.exec(
        select(Tarama).where(Tarama.kullanici_id.in_(kullanici_idleri)).order_by(Tarama.tarih.desc())
    ).all()
    return [
        {
            "tarama_id": t.id,
            "tarih": t.tarih,
            "durum": t.durum,
            "risk_skoru": t.risk_skoru,
            "kayit_sayisi": len(session.exec(select(Kayit).where(Kayit.tarama_id == t.id)).all()),
        }
        for t in taramalar
    ]


@app.patch("/tovbe/{oneri_id}")
def tovbe_durum_guncelle(
    oneri_id: int,
    istek: TovbeDurumIstek,
    session: Session = Depends(get_session),
    eposta: str = Depends(gecerli_eposta),
):
    if istek.durum not in ("yapilacak", "yapildi", "yoksay"):
        raise HTTPException(400, "gecersiz durum")

    oneri = session.get(TovbeOnerisi, oneri_id)
    if oneri is None:
        raise HTTPException(404, "oneri bulunamadi")

    kayit = session.get(Kayit, oneri.kayit_id)
    tarama = session.get(Tarama, kayit.tarama_id) if kayit else None
    kullanici = session.get(Kullanici, tarama.kullanici_id) if tarama else None
    if kullanici is None or kullanici.eposta != eposta:
        raise HTTPException(403, "bu oneri sana ait degil")

    oneri.durum = istek.durum
    session.add(oneri)
    session.commit()
    return {"id": oneri.id, "durum": oneri.durum}


@app.patch("/kayit/{kayit_id}")
def kayit_itiraz_guncelle(
    kayit_id: int,
    istek: KayitItirazIstek,
    session: Session = Depends(get_session),
    eposta: str = Depends(gecerli_eposta),
):
    kayit = session.get(Kayit, kayit_id)
    if kayit is None:
        raise HTTPException(404, "kayit bulunamadi")

    tarama = session.get(Tarama, kayit.tarama_id) if kayit.tarama_id else None
    kullanici = session.get(Kullanici, tarama.kullanici_id) if tarama else None
    if kullanici is None or kullanici.eposta != eposta:
        raise HTTPException(403, "bu kayit sana ait degil")

    kayit.itiraz_edildi = istek.itiraz_edildi
    session.add(kayit)
    session.commit()
    return {"id": kayit.id, "itiraz_edildi": kayit.itiraz_edildi}


@app.get("/admin")
def admin_sayfasi():
    # ponytail: normal sayfayla aynı arayüz - ad-soyad kilidi backend'de ADMIN_EPOSTA'ya göre
    # zaten kalkıyor (bkz. tarama_baslat), burada sadece ayrı/bookmarklanabilir bir giriş yolu var.
    return FileResponse("frontend/index.html")


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
