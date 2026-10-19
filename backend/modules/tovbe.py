"""Modül 3 — Dijital Tövbe (temel sürüm)."""
from backend.llm import sor
from backend.models import Kayit, TovbeOnerisi


def aksiyon_sec(kayit: Kayit) -> str | None:
    if kayit.risk == "veri_ifsasi":
        return "kaldirma_talebi"
    if kayit.dogruluk == "yanlis":
        return "anti_seo" if kayit.kaynak == "haber" else "kaldirma_talebi"
    if kayit.risk == "eski_icerik":
        return "arama_motoru"
    return None


def tovbe_et(kayitlar: list[Kayit]) -> list[TovbeOnerisi]:
    oneriler = []
    for k in kayitlar:
        aksiyon = aksiyon_sec(k)
        if aksiyon is None:
            continue
        taslak = sor(
            f"Şu içerik için '{aksiyon}' türünde kısa, kibar bir Türkçe talep/öneri metni yaz.\n"
            f"Başlık: {k.baslik}\nURL: {k.url}\nİçerik: {k.icerik}\n"
            "Hukuki madde numarası uydurma; emin değilsen [DOĞRULANACAK] yaz."
        )
        oneriler.append(TovbeOnerisi(kayit_id=k.id, aksiyon=aksiyon, taslak=taslak))
    return oneriler
