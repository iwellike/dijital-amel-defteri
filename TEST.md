# TEST — melike-amel-defteri Doğrulama ve Test Komutları

Kural: buraya yalnız gerçekten koşulmuş sonuç yazılır (bkz. `AGENTS.md`).

## 🧪 Komutlar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # tek seferlik
.venv/bin/python -m pytest -q                                         # tüm testler
.venv/bin/python -m pytest -q tests/test_tarayici.py                  # tek dosya
uvicorn backend.main:app --reload                                     # uçtan uca: http://localhost:8000/
```

## 📂 Test dosyaları

| dosya                   | kapsam                                     | test sayısı |
|-------------------------|--------------------------------------------|------------:|
| `test_tarayici.py`      | Modül 1 — ayak izi tarayıcı                |          20 |
| `test_akislar.py`       | API akışları: OTP, sahiplik, erişim, tövbe |          14 |
| `test_defter.py`        | Modül 2 — etiketleme, sıralama, risk skoru |           4 |
| `test_degerlendirme.py` | precision/recall değerlendirmesi           |           2 |
| `test_guvenlik.py`      | LLM JSON çıktısı allowlist kontrolü        |           1 |
| `test_llm.py`           | Claude yanıt ayrıştırma (thinking)         |           1 |

## 📊 Koşu karnesi

| tarih      | commit    | sonuç                                                    |
|------------|-----------|----------------------------------------------------------|
| 2026-12-03 | `180c145` | koşulmadı — `.venv` yok, sistem Python'unda `pytest` yok |

Not: `180c145`'te `gecerli_eposta()` demo için sabit e-posta döndürüyor; sahiplik/erişim
testleri (`test_baskasinin_*`, `test_dogrulama_akisi`) bu durumda başarısız olabilir — doğrulama kapısı geri açılınca yeniden koşulmalı.
