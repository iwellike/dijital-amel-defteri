"""Modül 2 — Amel Defteri Analizi."""
from backend.llm import sor_json
from backend.models import Kayit

PROMPT = """Aşağıdaki kayıt "{ad}" adlı kişi hakkında internette bulunan bir izdir.
Kişiyi aynı/benzer isimli başkalarından ayırt etmek için ek bilgi: {ek_bilgi}
Bu kayıt {kesinlik}.

Etiketle:
- duygu: "olumlu" | "olumsuz" | "notr"
- dogruluk: "dogru" | "yanlis" | "supheli"
- risk: "veri_ifsasi" | "itibar" | "eski_icerik" | "yok"
- eslesme: bu kayıt gerçekten "{ad}" kişisine mi ait, yoksa aynı/benzer isimli başka biri mi?
  "yuksek" | "dusuk" | "belirsiz" (ek bilgi verilmediyse veya karar veremiyorsan "belirsiz")
- gerekce: yukarıdaki etiketleri neden verdiğini açıklayan tek cümlelik kısa gerekçe
JSON anahtarları: duygu, dogruluk, risk, eslesme, gerekce

Kayıt:
{icerik}"""

RISK_PUANI = {"veri_ifsasi": 3, "itibar": 2, "eski_icerik": 1, "yok": 0}
# LLM'in dondurdugu JSON dogrudan guvenilmez (prompt injection riski) -
# yalnizca bu alanlar + bu degerler kabul edilir, gerisi atilir.
GECERLI_DEGERLER = {
    "duygu": {"olumlu", "olumsuz", "notr"},
    "dogruluk": {"dogru", "yanlis", "supheli"},
    "risk": {"veri_ifsasi", "itibar", "eski_icerik", "yok"},
    "eslesme": {"yuksek", "dusuk", "belirsiz"},
}
GEREKCE_MAX_UZUNLUK = 240


def etiketle(kayit: Kayit, ad: str, ek_bilgi: str | None = None) -> Kayit:
    kesinlik = (
        "kullanıcının kendi doğruladığı kullanıcı adı/e-posta ile doğrudan bulundu (yüksek güven)"
        if not kayit.supheli
        else "yalnızca ad-soyad temelli arama/tahminle bulundu (başka bir kişiye ait olabilir, düşük güven)"
    )
    etiket = sor_json(
        PROMPT.format(ad=ad, ek_bilgi=ek_bilgi or "(verilmedi)", kesinlik=kesinlik, icerik=kayit.icerik)
    )
    for alan, gecerli in GECERLI_DEGERLER.items():
        deger = etiket.get(alan)
        if deger in gecerli:
            setattr(kayit, alan, deger)
    gerekce = etiket.get("gerekce")
    if isinstance(gerekce, str):
        kayit.gerekce = gerekce.strip()[:GEREKCE_MAX_UZUNLUK]
    return kayit


def risk_skoru(kayitlar: list[Kayit]) -> int:
    """0-100 arası basit skor."""
    if not kayitlar:
        return 0
    toplam = sum(RISK_PUANI.get(k.risk or "yok", 0) for k in kayitlar)
    return round(100 * toplam / (3 * len(kayitlar)))


def defter_cikar(kayitlar: list[Kayit], ad: str, ek_bilgi: str | None = None) -> dict:
    etiketli = []
    for k in kayitlar:
        try:
            etiketli.append(etiketle(k, ad, ek_bilgi))
        except Exception as e:  # tek kaydin LLM/JSON hatasi tum analizi dusurmesin
            print(f"[defter_cikar] '{k.baslik}' etiketlenemedi: {e}")
            etiketli.append(k)  # etiketsiz ama kayipsiz devam
    # once eslesmesi dusuk/belirsiz olanlar sona, sonra zaman cizelgesi
    etiketli.sort(key=lambda k: (k.eslesme == "dusuk", k.tarih is None, k.tarih))
    return {"kayitlar": etiketli, "risk_skoru": risk_skoru(etiketli)}
