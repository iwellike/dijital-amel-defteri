# specs/_MEETINGS — Toplantı ve Karar Belleği

Danışman görüşmeleri, proje toplantıları, jüri/sergi geri bildirimleri ve bunların transkriptleri/notları
**yalnız bu dizinde** tutulur. Bir kararın "neden" alındığı sorulduğunda ilk bakılacak yer burasıdır.
Kurallar `AGENTS.md` → "Toplantı ve Karar Belleği" bölümüne bağlıdır.

## İsimlendirme

```
YYYY-MM-DD-HHMM-<kisa-aciklama>.<uzanti>
```

- `HHMM` isteğe bağlıdır; aynı gün birden fazla toplantı varsa zorunludur.
- `<kisa-aciklama>`: küçük harf, tireli, Türkçe karaktersiz (ör. `danisman-kapsam`, `ara-sunum-geri-bildirim`).
- Aynı toplantının dosyaları **aynı taban adı** taşır:

| dosya                           | ne                           | kim yazar    |
|---------------------------------|------------------------------|--------------|
| `2026-12-10-1400-danisman.txt`  | ham transkript / ASR çıktısı | insan ekler  |
| `2026-12-10-1400-danisman.docx` | ham not (varsa)              | insan ekler  |
| `2026-12-10-1400-danisman.md`   | özet + kararlar + aksiyonlar | agent derler |

Ham dosya **değiştirilmez** (ASR hataları dahil); düzeltme/yorum yalnız `.md` özetinde yapılır.
Birden çok dosyalı bir toplantı (sunum, ekran görüntüsü vb.) için aynı taban adla klasör açılır.

## `.md` özet şablonu

```markdown
# YYYY-MM-DD — <başlık>

Katılımcılar: <ad (rol)>, ...
Kaynak: `<ham dosya adı>` (yoksa: "ham kayıt yok, notlardan")

## Özet (agent derlemesi)
1. ...

## Kararlar
| #  | karar | karar veren | yansıdığı yer           |
|----|-------|-------------|-------------------------|
| K1 | ...   | danışman    | `CLAUDE.md` → Kapsam    |

## Aksiyonlar
| #  | iş  | sorumlu | durum                 |
|----|-----|---------|-----------------------|
| A1 | ... | Melike  | `TODO.md`'ye eklendi  |

## Açık sorular
- ... (→ `TODO.md` "Açık kararlar")

## Ham transkript (ilgili kısım, olduğu gibi)
```

## Gizlilik

Repo GitHub'da tutulduğu için:
- Üçüncü kişilerin (toplantıya katılmayan) kişisel verisi, tarama sonuçlarından gerçek kişi örnekleri,
  API anahtarı ve parola transkripte/özete **girmez**; varsa `.md`'de `[ÇIKARILDI]` ile maskelenir,
  ham dosya commit edilmeden önce insan tarafından temizlenir.
- Not/puan/değerlendirme gibi hassas akademik bilgi yalnız insan onayıyla eklenir.

## Dizin

| tarih | toplantı | özet |
|-------|----------|------|

(Henüz kayıt yok. İlk görüşme eklendiğinde agent bu tabloya satır ekler.)
