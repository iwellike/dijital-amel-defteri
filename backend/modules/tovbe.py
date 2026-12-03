"""Modül 3 — Dijital Tövbe (temel sürüm)."""
from backend.llm import sor
from backend.models import Kayit, TovbeOnerisi

# CLAUDE.md'de dogrulandi (2026-11-16, kvkk.gov.tr/Icerik/6776/2020-481) - LLM'in madde
# numarasi uydurmasina gerek kalmasin diye kaldirma/arama-motoru taleplerine hazir veriliyor.
KVKK_DAYANAK = (
    "KVKK'da (6698 sayılı Kanun) \"unutulma hakkı\" adıyla ayrı bir madde yok; hak KVKK m.4 (genel "
    "ilkeler), m.7 (silme/yok etme/anonimleştirme) ve m.11 (ilgili kişinin silme/yok etme talep hakkı) "
    "ile Anayasa m.20 (özel hayatın gizliliği/kişisel verilerin korunması) ve Türk Medeni Kanunu'nun "
    "kişilik haklarına ilişkin hükümlerinden türetiliyor. Arama motorları özelinde KVK Kurulu'nun "
    "23.06.2020 tarih ve 2020/481 sayılı kararı (\"Unutulma Hakkı Rehberi\") uygulanıyor - ad-soyad "
    "aramasında çıkan, güncelliğini yitirmiş/orantısız sonuçların indeksten çıkarılması talep edilebilir."
)
HUKUKI_DAYANAK_GEREKEN = {"kaldirma_talebi", "arama_motoru", "llm_duzeltme"}

# Gercek, dogrulanmis hedef bilgisi/baglanti (WebSearch ile dogrulandi, 2026-11-19).
# LLM'e URL uretmesi birakilmaz (hallucinasyon riski) - taslaga sabit metin olarak eklenir.
GOOGLE_KALDIRMA_FORMU = "https://support.google.com/websearch/contact/content_removal_form?hl=tr"
INSTAGRAM_GIZLILIK_FORMU = "https://help.instagram.com/contact/504521742987441"

# LLM'in kendi egitim/yanit verisindeki yanlis bilgiyi duzeltme kanallari - WebSearch ile
# dogrulandi (2026-12-03). Saglayici kayit.baslik'taki "{saglayici}: ... kimdir?" onekinden okunur.
LLM_DUZELTME_KANALLARI = {
    "gemini": (
        'Gemini yanıtının altındaki "Diğer (⋮)" menüsünden "Yasal sorunu bildir" (Report legal issue) '
        "seçeneğini kullanın, veya Gemini Apps Yardım Merkezi üzerinden düzeltme talebi oluşturun: "
        "https://support.google.com/gemini/answer/16279220"
    ),
    "claude": (
        "Anthropic'e privacy@anthropic.com adresinden düzeltme talebi gönderin "
        "(gerekirse dpo@anthropic.com adresini CC'leyin)."
    ),
}


def _hedef_bilgisi(kayit: Kayit, aksiyon: str) -> str | None:
    """Taslagin nereye gonderilecegini belirten, LLM'den bagimsiz sabit bilgi."""
    if aksiyon == "arama_motoru":
        return f"Google'ın Unutulma Hakkı (Right to be Forgotten) kaldırma formu: {GOOGLE_KALDIRMA_FORMU}"
    if aksiyon == "llm_duzeltme":
        saglayici = (kayit.baslik or "").split(":", 1)[0].strip().lower()
        kanal = LLM_DUZELTME_KANALLARI.get(saglayici)
        return kanal or "Bu yapay zeka sağlayıcısı için doğrulanmış bir düzeltme kanalı [DOĞRULANACAK]."
    if aksiyon == "kaldirma_talebi":
        if "instagram.com" in (kayit.url or ""):
            return f"Instagram gizlilik ihlali bildirme formu: {INSTAGRAM_GIZLILIK_FORMU}"
        return "Bu talebi, içeriği yayınlayan site/platformun kendi iletişim veya kaldırma formu üzerinden iletin."
    return None


def aksiyon_sec(kayit: Kayit) -> str | None:
    if kayit.risk == "veri_ifsasi":
        return "kaldirma_talebi"
    if kayit.dogruluk == "yanlis":
        if kayit.kaynak == "haber":
            return "anti_seo"
        if kayit.kaynak == "llm":
            return "llm_duzeltme"
        return "kaldirma_talebi"
    if kayit.risk == "eski_icerik":
        return "arama_motoru"
    return None


def tovbe_et(kayitlar: list[Kayit]) -> list[TovbeOnerisi]:
    oneriler = []
    for k in kayitlar:
        aksiyon = aksiyon_sec(k)
        if aksiyon is None:
            continue
        hukuki_baglam = f"Hukuki dayanak (doğrulanmış, olduğu gibi kullan): {KVKK_DAYANAK}\n" if aksiyon in HUKUKI_DAYANAK_GEREKEN else ""
        taslak = sor(
            f"Şu içerik için '{aksiyon}' türünde kısa, kibar bir Türkçe talep/öneri metni yaz.\n"
            f"{hukuki_baglam}"
            f"Başlık: {k.baslik}\nURL: {k.url}\nİçerik: {k.icerik}\n"
            "Hukuki madde numarası uydurma; yukarıda dayanak verilmediyse ve emin değilsen [DOĞRULANACAK] yaz."
        )
        hedef = _hedef_bilgisi(k, aksiyon)
        if hedef:
            taslak = f"{taslak}\n\n---\nNereye gönderilir: {hedef}"
        oneriler.append(TovbeOnerisi(kayit_id=k.id, aksiyon=aksiyon, taslak=taslak))
    return oneriler
