"""Elle etiketlenmiş küçük pilot küme ile LLM etiketlerinin doğruluğunu ölçer.

Kullanım: python -m backend.degerlendirme [pilot_kume.json]
"""
import json
import sys
from collections import defaultdict

from sqlmodel import Session, select

from backend.db import engine
from backend.models import Kayit

ALANLAR = ("dogruluk", "risk", "eslesme")


def hesapla(dogru_etiketler: list[dict], kayitlar_by_id: dict[int, Kayit]) -> dict:
    """dogru_etiketler: [{"kayit_id": int, "dogruluk"|"risk"|"eslesme": "..."}, ...]
    Bir etiket alani None/eksikse o kayit o alan icin degerlendirmeye girmez.
    """
    sonuc = {}
    for alan in ALANLAR:
        tp, fp, fn = defaultdict(int), defaultdict(int), defaultdict(int)
        dogru_sayisi = toplam = 0
        for etiket in dogru_etiketler:
            gercek = etiket.get(alan)
            kayit = kayitlar_by_id.get(etiket["kayit_id"])
            if kayit is None or gercek is None:
                continue
            tahmin = getattr(kayit, alan)
            toplam += 1
            if tahmin == gercek:
                dogru_sayisi += 1
                tp[gercek] += 1
            else:
                fn[gercek] += 1
                if tahmin is not None:
                    fp[tahmin] += 1

        siniflar = {}
        for sinif in set(tp) | set(fp) | set(fn):
            p_payda, r_payda = tp[sinif] + fp[sinif], tp[sinif] + fn[sinif]
            siniflar[sinif] = {
                "precision": round(tp[sinif] / p_payda, 2) if p_payda else None,
                "recall": round(tp[sinif] / r_payda, 2) if r_payda else None,
                "n": tp[sinif] + fn[sinif],
            }
        sonuc[alan] = {
            "dogruluk_orani": round(dogru_sayisi / toplam, 2) if toplam else None,
            "n": toplam,
            "siniflar": siniflar,
        }
    return sonuc


def rapor_yazdir(sonuc: dict) -> None:
    for alan, veri in sonuc.items():
        print(f"\n{alan}  (n={veri['n']}, dogruluk={veri['dogruluk_orani']})")
        for sinif, m in sorted(veri["siniflar"].items()):
            print(f"  {sinif:12s} precision={m['precision']} recall={m['recall']} (n={m['n']})")


if __name__ == "__main__":
    yol = sys.argv[1] if len(sys.argv) > 1 else "degerlendirme_seti.json"
    with open(yol, encoding="utf-8") as f:
        dogru_etiketler = json.load(f)["kayitlar"]

    with Session(engine) as session:
        idler = [e["kayit_id"] for e in dogru_etiketler]
        kayitlar = session.exec(select(Kayit).where(Kayit.id.in_(idler))).all()
        kayitlar_by_id = {k.id: k for k in kayitlar}

    rapor_yazdir(hesapla(dogru_etiketler, kayitlar_by_id))
