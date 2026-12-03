# Changelog — melike-amel-defteri

Tüm önemli değişiklikler bu dosyada kronolojik olarak listelenir (en yeni üstte).

## [Unreleased]

### Docs
- Hibrit zeka takip standardı: `AGENTS.md`, `Prompt.md`, `TODO.md`, `WALKTHROUGH.md`, `Changelog.md`, `TEST.md`.
- `CLAUDE.md`'ye çalışma kuralları için `AGENTS.md` yönlendirmesi.
- `specs/_MEETINGS/README.md` — toplantı ve karar belleği (isimlendirme, özet şablonu, gizlilik); `AGENTS.md`'de ilgili bölüm.

### Added
- `scripts/md-align-tables.py` — markdown tablo hizalayıcı (r-lab'dan).

## 2026-12-03 — `180c145`
### Added
- İlk sürüm: FastAPI backend (tarayıcı, defter, tövbe, kimlik modülleri), statik frontend, testler, Render yapılandırması.
### Changed
- Demo için e-posta/OTP giriş doğrulaması geçici olarak kapatıldı (geri alınacak, bkz. `TODO.md`).
