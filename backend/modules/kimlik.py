"""Modül 0 — E-posta doğrulama (CLAUDE.md etik şartı: sahiplik doğrulaması)."""
import hashlib
import os
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlmodel import Session, select

from backend.models import DogrulamaKodu, Oturum

KOD_GECERLILIK = timedelta(minutes=10)
KOD_BEKLEME = timedelta(seconds=30)  # ayni epostaya art arda kod gonderimini sinirla
OTURUM_GECERLILIK = timedelta(days=30)
MAX_DENEME = 5


def _hash(kod: str) -> str:
    return hashlib.sha256(kod.encode()).hexdigest()


def _kod_gonder(eposta: str, kod: str) -> None:
    kullanici = os.getenv("SMTP_KULLANICI")
    sifre = os.getenv("SMTP_SIFRE")
    if not kullanici or not sifre:
        print(f"[kimlik] {eposta} icin dogrulama kodu: {kod}")
        return

    mesaj = EmailMessage()
    mesaj["Subject"] = "Dijital Amel Defteri - Dogrulama Kodu"
    mesaj["From"] = kullanici
    mesaj["To"] = eposta
    mesaj.set_content(f"Dogrulama kodunuz: {kod}\nBu kod 10 dakika gecerlidir.")

    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(host, port) as smtp:
        smtp.login(kullanici, sifre)
        smtp.send_message(mesaj)


def giris_baslat(eposta: str, session: Session) -> None:
    """ValueError: cok sik kod istendi (KOD_BEKLEME icinde tekrar istek)."""
    simdi = datetime.now(timezone.utc)
    for eski in session.exec(select(DogrulamaKodu).where(DogrulamaKodu.eposta == eposta)).all():
        olusturulma = eski.son_gecerlilik - KOD_GECERLILIK
        if simdi - olusturulma < KOD_BEKLEME:
            raise ValueError(f"cok sik kod istendi, {int(KOD_BEKLEME.total_seconds())} saniye sonra tekrar dene")
        session.delete(eski)
    kod = f"{secrets.randbelow(1_000_000):06d}"
    session.add(DogrulamaKodu(
        eposta=eposta,
        kod_hash=_hash(kod),
        son_gecerlilik=datetime.now(timezone.utc) + KOD_GECERLILIK,
    ))
    session.commit()
    _kod_gonder(eposta, kod)


def kod_dogrula(eposta: str, kod: str, session: Session) -> str:
    """Doğruysa oturum token'ı döner, yanlış/süresi geçmişse ValueError fırlatır."""
    kayit = session.exec(select(DogrulamaKodu).where(DogrulamaKodu.eposta == eposta)).first()
    if kayit is None:
        raise ValueError("once /giris ile kod isteyin")

    simdi = datetime.now(timezone.utc)
    if simdi > kayit.son_gecerlilik or kayit.deneme_sayisi >= MAX_DENEME:
        session.delete(kayit)
        session.commit()
        raise ValueError("kodun suresi doldu veya cok fazla yanlis deneme, yeni kod isteyin")

    if _hash(kod) != kayit.kod_hash:
        kayit.deneme_sayisi += 1
        if kayit.deneme_sayisi >= MAX_DENEME:
            session.delete(kayit)
        else:
            session.add(kayit)
        session.commit()
        raise ValueError("kod yanlis")

    session.delete(kayit)
    token = secrets.token_urlsafe(32)
    session.add(Oturum(token=token, eposta=eposta, son_gecerlilik=simdi + OTURUM_GECERLILIK))
    session.commit()
    return token


def admin_oturum_ac(eposta: str, session: Session) -> str | None:
    """ADMIN_EPOSTA icin OTP adimini atlar, dogrudan oturum acar.
    ponytail: sadece gelistirme kolayligi icin - production'a tasinirken kaldirilmali/kisitlanmali."""
    if eposta != os.getenv("ADMIN_EPOSTA"):
        return None
    token = secrets.token_urlsafe(32)
    session.add(Oturum(token=token, eposta=eposta, son_gecerlilik=datetime.now(timezone.utc) + OTURUM_GECERLILIK))
    session.commit()
    return token


def oturum_eposta(token: str, session: Session) -> str | None:
    oturum = session.exec(select(Oturum).where(Oturum.token == token)).first()
    if oturum is None or oturum.son_gecerlilik < datetime.now(timezone.utc):
        return None
    return oturum.eposta


def oturum_sil(token: str, session: Session) -> None:
    oturum = session.exec(select(Oturum).where(Oturum.token == token)).first()
    if oturum is not None:
        session.delete(oturum)
        session.commit()
