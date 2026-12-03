# Prompt.md — İstek & Yanıt Kayıt Kütüğü (melike-amel-defteri)

Bu dosya, insan (Melike Tıkır / danışman Nurettin Şenyer) ile AI coding agent (Claude Code vb.)
arasındaki istemleri, tarihlerini ve eylem/yanıt özetlerini kronolojik olarak tutar.
Kural: istem birebir yazılır; yanıt, yapılanın özetidir. Bkz. `AGENTS.md`.

Şablon:

```text
## 📅 YYYY-MM-DD HH:MM (+03:00) — <kimden>

### 📥 Kullanıcı İstemi (Prompt):
<istem, birebir>

### 📤 AI Yanıtı & Eylem Özeti:
* ...
```

---

## 📅 2026-12-03 (+03:00) — Nurettin Şenyer

### 📥 Kullanıcı İstemi (Prompt):
```text
/home/seyyah/works/xtatistix/r-lab reposunda olan md hibrit zeka (insan ve ai coding agent) sistematigini, melike-amel-defteri reposuna da uyarla
```

### 📤 AI Yanıtı & Eylem Özeti:
* r-lab'daki "Hibrit Zeka Geliştirme İş Akışı" (`AGENTS.md`) ve 6 kanonik dosya standardı incelendi.
* Bu repoya uyarlanarak oluşturuldu: `AGENTS.md`, `Prompt.md`, `TODO.md`, `WALKTHROUGH.md`, `Changelog.md`, `TEST.md`.
* Roller bitirme projesine göre yeniden tanımlandı: Melike (proje/rapor sahibi), danışman (kapsam/onay), agent (uygulama/test).
* r-lab'a özgü kısımlar (GitHub Projects board, R motoru/CLI harness, Excel senaryo kaynağı, Stata) alınmadı.
* Etik kapı kuralı eklendi; demo için kapatılan e-posta doğrulaması `TODO.md`'ye P0 geri alma maddesi olarak yazıldı.
* `scripts/md-align-tables.py` (r-lab'dan) kopyalandı; `CLAUDE.md`'ye `AGENTS.md` yönlendirmesi eklendi.

---

## 📅 2026-12-03 (+03:00) — Nurettin Şenyer

### 📥 Kullanıcı İstemi (Prompt):
```text
specs/_MEETINGS sistematigini de uret
```

### 📤 AI Yanıtı & Eylem Özeti:
* r-lab `specs/_MEETINGS/` deseni (ham transkript + agent özeti `.md`) incelendi ve uyarlandı.
* `specs/_MEETINGS/README.md`: isimlendirme, `.md` özet şablonu (özet/kararlar/aksiyonlar/açık sorular/ham alıntı), gizlilik kuralı, dizin tablosu.
* `AGENTS.md`'ye "Toplantı ve Karar Belleği" bölümü: yeni kayıt geldiğinde agent'ın 5 adımı (özet → kararları `CLAUDE.md`/`AGENTS.md`'ye → aksiyonları `TODO.md`'ye → dizin → kayıt dosyaları).
* Gerçek toplantı kaydı olmadığı için örnek/uydurma toplantı notu eklenmedi.
