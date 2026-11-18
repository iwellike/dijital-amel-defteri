"""Modül 2 — Amel Defteri Analizi."""
import re

from backend.llm import sor_json
from backend.models import Kayit

PROMPT = """Aşağıdaki kayıt "{ad}" adlı kişi hakkında internette bulunan bir izdir.
Kişiyi aynı/benzer isimli başkalarından ayırt etmek için ek bilgi: {ek_bilgi}
Deterministik kontrol (sen karar ver, bu sadece bir ipucu): {ek_bilgi_sinyali}
Bu kayıt {kesinlik} bulundu.

Etiketle:
- duygu: "olumlu" | "olumsuz" | "notr"
- dogruluk: "dogru" | "yanlis" | "supheli"
- risk: "veri_ifsasi" | "itibar" | "eski_icerik" | "yok"
- eslesme: bu kayıt gerçekten "{ad}" kişisine mi ait, yoksa aynı/benzer isimli başka biri mi?
  "yuksek": "{ad}" kayıtta (başlık, kullanıcı adı veya içerik) geçiyor ve bunu çürüten bir bilgi yok.
  "dusuk": içerikte "{ad}" yerine açıkça FARKLI bir isim/kimlik görülüyor (ör. başka bir ad-soyad).
  "belirsiz": ne destekleyen ne çürüten hiçbir isim sinyali yok.
  Ek bilgi sadece "yuksek"/"belirsiz" arasında kalındığında tercih belirlemek içindir;
  ek bilginin VERİLMEMİŞ olması tek başına "belirsiz" ya da "dusuk" sebebi DEĞİLDİR.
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


def _ek_bilgi_sinyali(ek_bilgi: str | None, icerik: str) -> str:
    """Ek bilgideki kelimelerin icerikte gecip gecmedigine dair basit, deterministik bir
    sinyal - LLM'in ek bilgiyi gercekten kullanip kullanmadigina çapa olsun diye; karari
    hala LLM verir, bu sadece bir ipucu metnidir."""
    if not ek_bilgi or not ek_bilgi.strip():
        return "(ek bilgi verilmedi)"
    kelimeler = {k for k in re.split(r"\W+", ek_bilgi.lower()) if len(k) > 2}
    icerik_kucuk = icerik.lower()
    bulunan = sorted(k for k in kelimeler if k in icerik_kucuk)
    if not bulunan:
        return "ek bilgideki hicbir kelime icerikte gecmiyor (tek basina 'dusuk' sebebi degil)"
    return f"ek bilgideki şu kelime(ler) icerikte geciyor: {', '.join(bulunan)}"


def etiketle(kayit: Kayit, ad: str, ek_bilgi: str | None = None) -> Kayit:
    # Bu sadece ek bir ipucu - asil karari kaydin icerigi belirlemeli. Ozellikle tahminle
    # bulunan kayitlarda icerik baskasina ait oldugunu acikca gosteriyorsa (farkli isim gibi)
    # bunu "dusuk" olarak degerlendir; icerik celiski gostermiyorsa tahmin olmasi tek basina
    # "dusuk" sebebi degildir.
    kesinlik = (
        "kullanıcının kendi doğruladığı kullanıcı adı/e-posta ile"
        if not kayit.supheli
        else "yalnızca kullanıcı adı tahminiyle - profilin gerçekten bu kişiye mi ait olduğunu içerikten kontrol et"
    )
    etiket = sor_json(
        PROMPT.format(
            ad=ad,
            ek_bilgi=ek_bilgi or "(verilmedi)",
            ek_bilgi_sinyali=_ek_bilgi_sinyali(ek_bilgi, kayit.icerik),
            kesinlik=kesinlik,
            icerik=kayit.icerik,
        )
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
    """0-100 arası basit skor. eslesme="dusuk" (muhtemelen başka birine ait) kayıtlar
    sayılmaz - yoksa başkasının içeriği senin risk skorunu şişirir."""
    sayilanlar = [k for k in kayitlar if k.eslesme != "dusuk"]
    if not sayilanlar:
        return 0
    toplam = sum(RISK_PUANI.get(k.risk or "yok", 0) for k in sayilanlar)
    return round(100 * toplam / (3 * len(sayilanlar)))


def defter_cikar(kayitlar: list[Kayit], ad: str, ek_bilgi: str | None = None) -> dict:
    etiketli = []
    for k in kayitlar:
        try:
            etiketli.append(etiketle(k, ad, ek_bilgi))
        except Exception as e:  # tek kaydin LLM/JSON hatasi tum analizi dusurmesin
            print(f"[defter_cikar] '{k.baslik}' etiketlenemedi: {e}")
            etiketli.append(k)  # etiketsiz ama kayipsiz devam
    # once eslesme guvenine gore (yuksek -> belirsiz/yok -> dusuk), sonra zaman cizelgesi
    eslesme_sirasi = {"yuksek": 0, "dusuk": 2}
    etiketli.sort(key=lambda k: (eslesme_sirasi.get(k.eslesme, 1), k.tarih is None, k.tarih))
    return {"kayitlar": etiketli, "risk_skoru": risk_skoru(etiketli)}
