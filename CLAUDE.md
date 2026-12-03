# Dijital Amel Defteri — Proje Bağlamı

Bu dosya Claude Code için proje bağlamıdır. Her oturumun başında oku.

## Proje kimdir, ne içindir
- Geliştirici: Melike Tıkır — Yazılım Mühendisliği öğrencisi, Samsun Üniversitesi.
- Tür: Bitirme projesi.
- Konuyu öneren ve onaylayan: Nurettin Şenyer (Ekim 2026).

## Fikir (hocanın anlattığı şekliyle)
"Amel defteri" metaforu: insanın yaptıklarının kaydı. Dijital karşılığı **dijital ayak izi**.
1. **Dijital ayak izi** — İnternette bir kişi hakkında kaydedilmiş her şey (haberler, sosyal medya, arama sonuçları, yapay zekâ modellerinin o kişi hakkında "bildikleri").
2. **Amel defteri** — Bu izleri toplayıp kişinin önüne bir defter olarak koymak.
3. **Dijital tövbe** — "Hakkımda yanlış bilinenler var, temizle." Yanlış/olumsuz içeriği tespit edip temizleme yolları önermek. Hocanın ifadesiyle anti-SEO'nun yapay zekâlı versiyonu.
4. **Ölçek** — Bireyden topluma: "Türk toplumunun amel defteri". Örn. LLM'lerin İngilizce veri yüzünden Türkleri yanlış temsil etmesi (Türkleri Arap sanması gibi).

## Mimari (pipeline)
```
Tara (Modül 1) → Defteri çıkar (Modül 2) → Tövbe (Modül 3)
                                   └→ Faz 2: Toplum düzeyi LLM benchmark + unlearning
```

### Modül 1 — Ayak İzi Tarayıcı (`backend/modules/tarayici.py`)
Girdi: ad soyad, kullanıcı adları, e-posta (kullanıcının KENDİ bilgileri).
Kaynaklar:
- Web/haber araması (arama API'si — sağlayıcı seçilecek)
- Açık sosyal medya profilleri (Melike'nin Playwright/Apify deneyimi var)
- E-posta veri sızıntısı kontrolü (Have I Been Pwned — uygulandı, `HIBP_API_KEY` gerektirir, ücretli; anahtar yoksa atlanır)
- LLM sorgulama: birkaç modele "X kimdir?" sorup cevapları kaydetmek (projeyi farklı kılan kısım)
Çıktı: `Kayit` listesi (bkz. `backend/models.py`).

### Modül 2 — Amel Defteri Analizi (`backend/modules/defter.py`)
Her kayıt LLM ile etiketlenir:
- duygu: olumlu / olumsuz / nötr
- doğruluk: doğru / yanlış / şüpheli (kaynaklar arası tutarlılık)
- risk: kişisel veri ifşası / itibar / eski içerik / yok
Çıktı: zaman çizelgesi + genel risk skoru.

### Modül 3 — Dijital Tövbe (`backend/modules/tovbe.py`)
Sorunlu her kayıt için aksiyon önerisi + taslak metin:
- site sahibine kaldırma talebi
- arama motoru kaldırma formu / KVKK başvurusu taslağı — "unutulma hakkı"nın hukuki dayanağı (DOĞRULANDI, 2026-11-16):
  KVKK'da (6698 sayılı Kanun) "unutulma hakkı" adıyla ayrı bir madde yok; hak, KVKK m.4 (genel ilkeler), m.7
  (silme/yok etme/anonimleştirme) ve m.11 (ilgili kişinin silme/yok etme talep hakkı) ile Anayasa m.20 (özel
  hayatın gizliliği/kişisel verilerin korunması) ve Türk Medeni Kanunu'nun kişilik haklarına ilişkin
  hükümlerinden türetiliyor. Arama motorları özelinde somut uygulama kriterleri KVK Kurulu'nun 23.06.2020
  tarih ve 2020/481 sayılı kararı ve bu karara dayanan "Unutulma Hakkı Rehberi"nde yer alıyor (ad-soyad
  aramasında çıkan, güncelliğini yitirmiş/orantısız sonuçların indeksten çıkarılması talebi). Kaynak:
  kvkk.gov.tr/Icerik/6776/2020-481. Tövbe taslaklarında KVKK başvurusu için bu dayanak kullanılabilir;
  LLM'in kendiliğinden madde numarası uydurmasına hâlâ izin verilmez (tovbe.py promptundaki "[DOĞRULANACAK]
  yaz" talimatı farklı/belirsiz durumlar için duruyor).
- anti-SEO: doğru içerik üretme önerileri
- gizlilik ayarı önerileri

### Faz 2 — Toplumun Amel Defteri (deney bölümü)
- LLM'lere Türkler/Türkiye hakkında çok dilli sistematik sorular → yanlış/önyargı ölçen benchmark
- Küçük açık kaynak bir modelde unlearning / düzeltme denemesi (model düzeyinde "tövbe")

## Kapsam (MVP)
- Modül 1 + 2: tam
- Modül 3: temel
- Faz 2: deney bölümü
- AÇIK KARAR: Bireysel araç mı, toplum/LLM katmanı mı öne çıkacak — henüz karar verilmedi.

## Etik (zorunlu)
Araç başkasını fişlemek için kullanılmamalı. Arama yalnızca kullanıcının **kendisi** hakkında yapılır; sahiplik doğrulaması (e-posta doğrulama, hesap bağlama vb.) gerekli. Raporda açıkça yer almalı.

## Teknoloji
- Backend: Python 3.11+, FastAPI
- Tarama: Playwright / Apify
- Analiz: `backend/llm.py` → `sor()`; sağlayıcı `.env`'deki `LLM_SAGLAYICI` ile seçilir (ollama | gemini | claude). Geliştirme ücretsiz: Ollama (yerel) veya Gemini Flash ücretsiz katmanı.
- Web arama: Tavily (ayda 1.000 ücretsiz kredi)
- Sosyal medya keşfi (kullanıcı adı verilmeden): Google Custom Search API (`GOOGLE_API_KEY`+`GOOGLE_CSE_ID`, günde 100 ücretsiz sorgu, gece yarısı Pasifik saatiyle sıfırlanır) + yedek olarak Tavily.
- DİKKAT: Gemini ücretsiz katmanında gönderilen veri Google tarafından ürün geliştirmede kullanılır → testlerde gerçek kişi verisi değil, Melike'nin kendi verisi veya uydurma örnekler kullanılır.
- Arayüz: demo için Streamlit; ileride Flutter olabilir

### Ücretsiz kota kullanımı (tek tarama başına)
- Tavily: 3 kredi (web + haber + sosyal-yedek) → ayda ~333 tarama ücretsiz sınırda.
- Google Custom Search: 1 sorgu (sosyal keşif) → günde ~100 tarama ücretsiz sınırda; `GOOGLE_API_KEY`/`GOOGLE_CSE_ID` boşsa hiç çağrılmaz, hata vermez.
- Gemini: 1 çağrı (`llm_sorgula` - "X kimdir?" sorgusu); günlük ücretsiz limit modele göre değişir, Google AI Studio panelinden kontrol edilmeli.
- Ollama (etiketleme + tövbe taslağı, varsayılan `LLM_SAGLAYICI`): yerel, ücretsiz, limitsiz.
- Hiçbir anahtar faturalandırmalı (billing açık) Google Cloud hesabına bağlı değilse, kota aşımı sadece hata/atlama ile sonuçlanır - otomatik ücretlendirme olmaz.

## Hibrit Zeka İş Akışı (İnsan + AI Coding Agent)
Roller, oturum takip standardı (6 kanonik dosya: `AGENTS.md`, `Prompt.md`, `TODO.md`,
`WALKTHROUGH.md`, `Changelog.md`, `TEST.md`), etik kapı ve `_Trash` kuralı **`AGENTS.md`**'de
tanımlıdır — tek doğruluk kaynağı odur. Oturuma başlarken `TODO.md`'yi oku; oturum sonunda
kanonik dosyaları güncelle.

## Çalışma kuralları
- Kod sade ve minimal olsun; gereksiz soyutlama yok.
- Rapor/araştırma için yalnızca kaynağı doğrulanmış bilgi yaz; doğrulanmamış noktaları "DOĞRULANACAK" diye işaretle.
- API anahtarları sadece `.env`'de; asla commit edilmez.
- Değişken/fonksiyon isimleri İngilizce veya Türkçe olabilir ama bir dosya içinde tutarlı olmalı.

## Çalıştırma
```
pip install -r requirements.txt
playwright install chromium   # sosyal_tara icin tek seferlik indirme
cp .env.example .env
uvicorn backend.main:app --reload
```
Arayüz aynı sunucudan `http://localhost:8000/` adresinde (`frontend/`, StaticFiles).
