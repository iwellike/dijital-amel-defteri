# WALKTHROUGH — melike-amel-defteri (Yürütülen İşler & Mimari Kararlar)

Her girdi: tarih — başlık; yapılan işlem, karar ve gerekçe, değişen dosyalar, doğrulama.

## 📅 2026-12-03 — Hibrit Zeka takip standardının kurulması

- **Yapılan işlem:** `xtatistix/r-lab`'daki insan + AI agent iş akışı bu repoya uyarlandı.
- **Kararlar:**
  1. 6 kanonik dosya (AGENTS / Prompt / TODO / WALKTHROUGH / Changelog / TEST) kökte tutulur.
     Gerekçe: insan–agent etkileşiminin izlenebilirliği; bitirme raporundaki "yapay zekâ kullanımı"
     bölümü için ham kaynak.
  2. `CLAUDE.md` proje bağlamı olarak kalır; çalışma kuralları `AGENTS.md`'ye ayrıldı (r-lab deseni).
  3. Roller bitirme projesine göre: Melike = proje/rapor sahibi, danışman = kapsam/onay, agent = uygulama/test.
  4. r-lab'a özgü olanlar alınmadı: GitHub Projects board ve öncelik kontrolü, R/Stata CLI harness,
     Excel senaryo kaynağı, çapraz repo terfi zinciri. Gerekirse sonradan eklenir.
  5. Etik kapı kuralı eklendi (sahiplik doğrulamasını atlatan değişiklikler geçici + işaretli + TODO'da).
- **Tespit:** Son commit (`180c145`) demo için e-posta doğrulamasını kapatmış → `TODO.md` P0.
- **Değişen dosyalar:** `AGENTS.md`, `Prompt.md`, `TODO.md`, `WALKTHROUGH.md`, `Changelog.md`, `TEST.md` (yeni);
  `scripts/md-align-tables.py` (r-lab'dan kopya); `CLAUDE.md` (yönlendirme bölümü).
- **Doğrulama:** Kod değişmedi; testler bu oturumda koşulamadı (bkz. `TEST.md`).
