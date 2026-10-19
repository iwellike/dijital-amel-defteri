"""Modül 2 — Amel Defteri Analizi."""
from backend.llm import sor_json
from backend.models import Kayit

PROMPT = """Aşağıdaki kayıt "{ad}" adlı kişi hakkında internette bulunan bir izdir.
Etiketle:
- duygu: "olumlu" | "olumsuz" | "notr"
- dogruluk: "dogru" | "yanlis" | "supheli"
- risk: "veri_ifsasi" | "itibar" | "eski_icerik" | "yok"
JSON anahtarları: duygu, dogruluk, risk

Kayıt:
{icerik}"""

RISK_PUANI = {"veri_ifsasi": 3, "itibar": 2, "eski_icerik": 1, "yok": 0}
# LLM'in dondurdugu JSON dogrudan guvenilmez (prompt injection riski) -
# yalnizca bu alanlar + bu degerler kabul edilir, gerisi atilir.
GECERLI_DEGERLER = {
    "duygu": {"olumlu", "olumsuz", "notr"},
    "dogruluk": {"dogru", "yanlis", "supheli"},
    "risk": {"veri_ifsasi", "itibar", "eski_icerik", "yok"},
}


def etiketle(kayit: Kayit, ad: str) -> Kayit:
    etiket = sor_json(PROMPT.format(ad=ad, icerik=kayit.icerik))
    for alan, gecerli in GECERLI_DEGERLER.items():
        deger = etiket.get(alan)
        if deger in gecerli:
            setattr(kayit, alan, deger)
    return kayit


def risk_skoru(kayitlar: list[Kayit]) -> int:
    """0-100 arası basit skor."""
    if not kayitlar:
        return 0
    toplam = sum(RISK_PUANI.get(k.risk or "yok", 0) for k in kayitlar)
    return round(100 * toplam / (3 * len(kayitlar)))


def defter_cikar(kayitlar: list[Kayit], ad: str) -> dict:
    etiketli = [etiketle(k, ad) for k in kayitlar]
    etiketli.sort(key=lambda k: (k.tarih is None, k.tarih))  # zaman çizelgesi
    return {"kayitlar": etiketli, "risk_skoru": risk_skoru(etiketli)}
