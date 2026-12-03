# AGENTS.md

Bu dosya tüm AI coding agent'ları (Claude Code, Codex CLI, GitHub Copilot vb.) içindir.
Proje bağlamı (fikir, modüller, teknoloji, etik) `CLAUDE.md`'dedir; burada tekrarlanmaz.
Bu dosya **nasıl çalışılacağını** tanımlar ve hibrit zeka iş akışı için tek doğruluk kaynağıdır.

## ▶ Toplantı ve Karar Belleği (`specs/_MEETINGS/`)

Danışman görüşmeleri, toplantılar, jüri/sergi geri bildirimleri ve transkriptleri yalnız
`specs/_MEETINGS/` altında tutulur. Ayrıntılı kural ve şablon: `specs/_MEETINGS/README.md`.

- **İsim:** `YYYY-MM-DD-HHMM-<kisa-aciklama>.{txt,docx,md}`; ham kayıt ve özet aynı taban adı taşır.
- **Ham dosyaya dokunma:** transkript olduğu gibi kalır; agent yalnız `.md` özet yazar.
- **Yeni kayıt geldiğinde agent:** (1) `.md` özeti şablona göre derler, (2) kararları ilgili yere
  yansıtır — proje kapsamı/fikir → `CLAUDE.md`, çalışma kuralı → `AGENTS.md`, (3) aksiyonları
  `TODO.md`'ye, açık soruları `TODO.md` → "Açık kararlar"a yazar, (4) README "Dizin" tablosuna satır
  ekler, (5) `Prompt.md`/`WALKTHROUGH.md`'yi günceller. Transkriptte açıkça geçmeyen kararı yazmaz;
  emin olmadığını "DOĞRULANACAK" diye işaretler.
- **Gizlilik:** repo GitHub'da; üçüncü kişi verisi, gerçek tarama örnekleri, anahtarlar transkripte girmez.

## Hibrit Zeka Geliştirme İş Akışı (İnsan + AI Coding Agent)

Proje, insanlar ile bir AI coding agent'ın iş bölümüyle geliştirilir. Bu bir bitirme
projesi olduğu için ek bir kural geçerlidir: **projenin sahibi ve raporun yazarı öğrencidir**;
agent hızlandırır ama kararları ve anlatıyı devralmaz.

### Roller ve sahiplik

- **Melike Tıkır (öğrenci, geliştirici) — PROJE sahibi.**
  - Bitirme raporu, sunum ve demo onundur; rapordaki her cümleyi açıklayabilmelidir.
  - Domain kararları: hangi kaynak taranır, etiket kategorileri (duygu/doğruluk/risk),
    risk skoru mantığı, tövbe aksiyon türleri.
  - `CLAUDE.md` proje bağlamını günceller.

- **Nurettin Şenyer (danışman) — KAPSAM ve ONAY.**
  - Konuyu önerir/onaylar; "AÇIK KARAR" maddelerini (ör. bireysel araç mı, toplum/LLM
    katmanı mı öne çıkacak) o kapatır.
  - Etik sınırlar (yalnız kendi hakkında arama, sahiplik doğrulaması) onun onayı olmadan gevşetilmez.

- **AI coding agent — UYGULAMA ve TEST.**
  - Yapar: modüllerin kodlanması, testlerin yazılıp koşulması, API/kota entegrasyonu,
    hata ayıklama, kanonik kayıt dosyalarının güncellenmesi.
  - Yapmaz: açık kararları kendi başına kapatmak, etik kapıları kapatmak/atlatmak,
    doğrulanmamış bilgiyi (kanun maddesi, kota, fiyat) rapora/koda kesin bilgi gibi yazmak.

### 📝 Oturum ve Belge Takip Standardı (ZORUNLU)

Her geliştirme oturumunda, insan–agent etkileşiminin geriye dönük izlenebilirliği için kök
dizindeki şu 6 kanonik dosya güncel tutulur:

1. **`AGENTS.md`** — Çalışma kuralları, roller (bu dosya; tek doğruluk kaynağı).
2. **`Prompt.md`** — İnsan istemleri (tarih damgalı, birebir) + AI eylem/yanıt özeti; kronolojik.
3. **`TODO.md`** — Aktif yol haritası, açık görevler, açık kararlar, sonraki adımlar.
4. **`WALKTHROUGH.md`** — Yapılan işler, mimari kararlar ve gerekçeleri, değişen dosyalar.
5. **`Changelog.md`** — Değişikliklerin kronolojik arşivi (Added/Changed/Fixed/Docs).
6. **`TEST.md`** — Test komutları, son koşu sonuçları (geçen/kalan/atlanan), doğrulama karnesi.

Kurallar:
- Oturum sonunda (veya anlamlı bir adım bitince) en az `Prompt.md` + ilgili diğerleri güncellenir.
- `Prompt.md`'ye istem **olduğu gibi** yazılır; yanıt kısmı yapılanın özetidir, sohbet dökümü değil.
- `TEST.md`'ye yalnız **gerçekten koşulmuş** sonuç yazılır; koşulamadıysa nedeniyle birlikte "koşulmadı" yazılır.
- Bu dosyalar bitirme raporunun "geliştirme süreci / yapay zekâ kullanımı" bölümünün ham kaynağıdır;
  bu yüzden dürüst ve eksiksiz tutulur.

### İş akışı döngüsü

1. **İnsan:** isteği/kararı verir (gerekirse `CLAUDE.md`'yi günceller); açık kararları `TODO.md`'ye yazar.
2. **Agent:** keşif — `CLAUDE.md`, `TODO.md`, son `WALKTHROUGH.md` girdisini okur.
3. **Agent:** uygular; `pytest` ile doğrular; gerekirse sunucuyu açıp uçtan uca dener.
4. **Agent:** 6 kanonik dosyayı günceller; açık soru varsa `TODO.md` → "Açık kararlar"a yazar
   ve varsayılanla devam eder (beklemez), varsayılanı belirtir.
5. **İnsan:** sonucu domain/etik açısından doğrular; commit/push kararı insandadır.

### Agent için kurallar

- **Etik kapı:** Tarama yalnız giriş yapmış kullanıcının **kendi** bilgileriyle yapılır.
  Sahiplik doğrulamasını (e-posta OTP vb.) kapatan/atlayan her değişiklik geçici olmalı,
  kodda `# ponytail:` yorumuyla işaretlenmeli ve `TODO.md`'ye geri alma maddesi olarak yazılmalıdır.
- **Gerçek kişi verisi:** Testlerde ve özellikle Gemini ücretsiz katmanında yalnız Melike'nin kendi
  verisi veya uydurma örnekler kullanılır.
- **Anahtarlar:** Yalnız `.env`'de; `.env` asla commit edilmez. Yeni anahtar gerekiyorsa `.env.example`'a boş olarak eklenir.
- **Kota:** Ücretsiz katman dışına taşan (faturalandırmalı) bir çağrı eklenmez; yeni dış çağrı
  eklenirse `CLAUDE.md` → "Ücretsiz kota kullanımı" güncellenir.
- **Doğrulanmamış bilgi:** Kaynağı doğrulanmamış iddia "DOĞRULANACAK" diye işaretlenir.
- **Sadelik:** Gereksiz soyutlama yok; bir dosya içinde isimlendirme dili (TR/EN) tutarlı.
- **Commit/push** yalnız insan isterse.

### Çok oturumlu işler (`specs/`)

Birden fazla oturuma yayılacak bir iş (ör. Faz 2 LLM benchmark, unlearning deneyi) başlarsa
`specs/<NNN-kisa-ad>/plan.md` açılır; başında "§0 Yeni oturum: buradan başla" bölümü bulunur
(durum, sıradaki adım). `TODO.md` ilgili maddeden bu plana bağlantı verir. Tek oturumluk işler için spec açılmaz.

### Markdown tabloları — insan-okur biçim (ZORUNLU)

`.md` dosyaları çoğunlukla ham metin olarak okunur. Tablolar hizalı (padded) yazılır:
her sütun en uzun hücre kadar genişletilir; hücre ~60 karakteri geçmez, uzun açıklama
tablonun altına yazılır; >6 sütun yerine iki dar tablo tercih edilir. Elle hizalama yapma:

```bash
python3 scripts/md-align-tables.py <dosya.md> [<dosya2.md> ...]
```

Yerinde düzenler, idempotenttir, kod bloklarına dokunmaz.

### `_Trash` çöp kutusu kuralı

`_Trash/` dizinleri, silinmeye kıyılamayan veya kararı verilmemiş içerik içindir; aktif kod/doküman değildir.
- `_Trash/` içeriğini kaynak/bağımlılık olarak kullanma; aramalarda hariç tut.
- `_Trash/` içeriğini silme (insanın kararı).
- Gereksiz gördüğün dosyayı silmek yerine `_Trash/`'e taşımayı **öner**; onay olmadan taşıma.
