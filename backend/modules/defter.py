"""Modül 2 — Amel Defteri Analizi."""
import os
import re
from collections import Counter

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
# eslesme'de anlasmazlik oldugunda cogunluk degil en temkinli oy kazanir (dusuk > belirsiz >
# yuksek) - yanlis kisiyi "yuksek" diye gostermek, dogru kisiyi atlamaktan daha kotu bir hata
# (bkz. tarayici.py'deki supheli=True degisikligi, ayni mantik). Kucuk test setinde Gemini ve
# Claude'un ayni yonde (asiri "yuksek") hata yaptigi, Groq'un tek basina dogru supheciliginin
# cogunlukla ezildigi gorulmustu.
ESLESME_ONCELIK = {"dusuk": 0, "belirsiz": 1, "yuksek": 2}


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


def _ortak_karar(etiketler: list[dict]) -> dict:
    """Birden fazla modelin etiketleri arasindan her alan icin cogunluk oyu secer
    (kategorik alanlarda tek modelin hatasi digerleriyle ezilir). gerekce icin ilk
    gecerli modelin metni kullanilir - serbest metinde oylama anlamsiz."""
    sonuc: dict = {}
    for alan, gecerli in GECERLI_DEGERLER.items():
        oylar = [e.get(alan) for e in etiketler if e.get(alan) in gecerli]
        if not oylar:
            continue
        if alan == "eslesme":
            sonuc[alan] = min(oylar, key=lambda o: ESLESME_ONCELIK[o])
        else:
            sonuc[alan] = Counter(oylar).most_common(1)[0][0]
    sonuc["gerekce"] = next((e.get("gerekce") for e in etiketler if isinstance(e.get("gerekce"), str)), None)
    return sonuc


def _hemfikir_mi(etiketler: list[dict]) -> bool:
    """1'den az etiket varsa (karsilastirilacak ikinci gorus yok) hemfikir sayilir.
    2+ etiket varsa her alanda ayni degeri vermis olmalilar."""
    if len(etiketler) < 2:
        return True
    for alan, gecerli in GECERLI_DEGERLER.items():
        degerler = {e.get(alan) for e in etiketler if e.get(alan) in gecerli}
        if len(degerler) > 1:
            return False
    return True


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
    prompt = PROMPT.format(
        ad=ad,
        ek_bilgi=ek_bilgi or "(verilmedi)",
        ek_bilgi_sinyali=_ek_bilgi_sinyali(ek_bilgi, kayit.icerik),
        kesinlik=kesinlik,
        icerik=kayit.icerik,
    )
    # Maliyeti minimumda tutmak icin once ucretsiz modellere soruluyor (LLM_ETIKETLEME_UCRETSIZ,
    # varsayilan gemini+groq). Ikisi hemfikirse Claude'a hic gidilmiyor - sadece anlasamazlarsa
    # (ya da hicbiri calismadiysa) ucretli hakem (LLM_ETIKETLEME_HAKEM, varsayilan claude)
    # devreye girip 3. oy olarak beraberligi bozuyor.
    ucretsiz = [s.strip() for s in os.getenv("LLM_ETIKETLEME_UCRETSIZ", "gemini,groq").split(",") if s.strip()]
    hakem = os.getenv("LLM_ETIKETLEME_HAKEM", "claude")
    etiketler = []
    oy_verenler = []  # hangi saglayicilar basariyla oy verdi - seffaflik icin gerekceye eklenir
    for s in ucretsiz:
        try:
            etiketler.append(sor_json(prompt, saglayici=s))
            oy_verenler.append(s)
        except Exception as e:  # anahtar yoksa / kota dolduysa diger modellerle devam
            print(f"[etiketle] {s} atlandı: {e}")
    hakem_cagrildi = not etiketler or not _hemfikir_mi(etiketler)
    if hakem_cagrildi:
        try:
            etiketler.append(sor_json(prompt, saglayici=hakem))
            oy_verenler.append(f"{hakem} (hakem)")
        except Exception as e:
            print(f"[etiketle] {hakem} atlandı: {e}")
    if not etiketler:
        return kayit

    etiket = _ortak_karar(etiketler)
    for alan, gecerli in GECERLI_DEGERLER.items():
        deger = etiket.get(alan)
        if deger in gecerli:
            setattr(kayit, alan, deger)
    gerekce = etiket.get("gerekce")
    if isinstance(gerekce, str):
        oy_notu = f" [oy: {', '.join(oy_verenler)}]" if oy_verenler else ""
        kayit.gerekce = gerekce.strip()[: GEREKCE_MAX_UZUNLUK - len(oy_notu)] + oy_notu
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
