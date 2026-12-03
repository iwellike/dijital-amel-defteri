# TODO — melike-amel-defteri (Aktif Yol Haritası & Görev Listesi)

> Kurallar ve roller: `AGENTS.md`. Proje bağlamı: `CLAUDE.md`.

## 🔴 Öncelikli (P0)

- [ ] **Sahiplik doğrulamasını geri aç (etik kapı):** `backend/main.py` → `gecerli_eposta()` demo için
  sabit `ADMIN_EPOSTA` döndürüyor (commit `180c145`). Sergi/demo sonrası yorumlu blok geri alınmalı.
  Aynı kapsamda `/oto-giris` gizli-link bypass'ı: prod'da `OTO_GIRIS_ANAHTARI` env'i kaldırılmalı.
  Raporda "sahiplik doğrulaması" anlatılırken bu geçici durum belirtilmeli.

## 🟡 Açık kararlar (insan/danışman kapatır)

- [ ] **Odak:** Bireysel araç mı, toplum/LLM katmanı (Faz 2) mı öne çıkacak? — `CLAUDE.md` "AÇIK KARAR".

## 🟢 Yol haritası (MVP kapsamı, `CLAUDE.md`)

- [ ] Modül 1 + 2 tam (tarayıcı + defter analizi) — mevcut durumu `TEST.md` ile doğrula.
- [ ] Modül 3 temel (tövbe taslakları) — KVKK dayanağı doğrulandı (2020/481), kalan belirsiz maddeler "[DOĞRULANACAK]".
- [ ] Faz 2 deney bölümü — başlarken `specs/001-toplum-benchmark/plan.md` aç (bkz. `AGENTS.md` → `specs/`).

## 🗂️ Toplantı belleği

- [ ] Geçmiş görüşmeleri (konu önerisi/onayı, Ekim 2026) varsa `specs/_MEETINGS/`'e ekle; agent özetini derlesin.

## ⚙️ Altyapı

- [ ] Yerel test ortamı: `.venv` yok, sistem Python'unda `pytest` kurulu değil → `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
