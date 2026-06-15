# 🔍 MySearch

**MySearch**, Python ile geliştirilmiş, önceden indeksleme yaparak ripgrep'e alternatif sunan hızlı bir dosya arama aracıdır.

---

## ✨ Özellikler

| Özellik | Açıklama |
|---|---|
| ⚡ Hızlı indeksleme | ThreadPoolExecutor ile paralel dosya tarama |
| 🔎 Fuzzy arama | Yaklaşık eşleşme — yazım hatalarını tolere eder |
| 🎯 Tam eşleşme | `--exact` ile birebir sonuç |
| 🧩 Regex desteği | `--regex` ile güçlü örüntü eşleştirme |
| 📍 Satır gösterimi | Sonuçlarda dosya adı + satır numarası + içerik |
| 🟡 Vurgulama | Eşleşen kelime terminalde sarı renkte gösterilir |
| 📊 İstatistik modu | İndeks hakkında özet bilgi |
| ⏱ Benchmark modu | Arama süresini ölçer |
| 🔄 Ripgrep fallback | Sonuç bulunamazsa otomatik olarak `rg`'ye düşer |
| 🧪 Birim testler | pytest ile kapsamlı test paketi |

---

## 📁 Proje Yapısı

```text
mysearch/
├── main.py            # CLI giriş noktası, bayrak ayrıştırma
├── search.py          # Arama motoru (fuzzy / exact / regex)
├── indexer.py         # Dizin tarama ve indeks oluşturma
├── test_mysearch.py   # Birim testler (pytest)
├── test.txt           # Örnek test dosyası
├── test2.txt          # Örnek test dosyası
├── mysearch.bat       # Windows CLI kısayolu
└── README.md
```

> `cache.json` indeks dosyası `mysearch index` komutuyla otomatik oluşturulur, repoya dahil değildir.

---

## 🚀 Kurulum

Gerekli paketleri yükleyin:

```bash
pip install rapidfuzz colorama pytest
```

İsteğe bağlı olarak ripgrep yükleyebilirsiniz (fallback için):

```bash
winget install BurntSushi.ripgrep
```

### Windows'ta global komut olarak kullanmak

`mysearch.bat` dosyasının içindeki yolu kendi kurulum dizininize göre düzenleyin:

```bat
@echo off
python C:\Users\KULLANICI_ADI\mysearch\main.py %*
```

Ardından `mysearch.bat` dosyasının bulunduğu klasörü sistem PATH'inize ekleyin. Bundan sonra her yerden `mysearch` komutuyla çalıştırabilirsiniz.

---

## 📖 Kullanım

### İndeks oluşturma

```bash
mysearch index           # mevcut klasörü indeksle
mysearch index klasor    # belirli bir klasörü indeksle
```

### Arama

```bash
mysearch login                   # fuzzy arama
mysearch login --exact           # tam eşleşme
mysearch login --no-fuzzy        # tam eşleşme (--exact ile aynı)
mysearch login --top 5           # en fazla 5 sonuç
mysearch "log.*n" --regex        # regex arama
mysearch "^login$" --regex       # sadece tek başına login olan satırlar
mysearch "login|python" --regex  # login VEYA python içeren satırlar
mysearch login --exact --top 5   # bayrakları birleştir
```

### Örnek çıktı

```
💡 Benzer kelimeler:
   -> logins
   -> logging

🔎 3 sonuç bulundu [fuzzy]

── test.txt
  100%  satır    1: login python search engine login login logins logging
── test2.txt
  100%  satır    1: login

⏱  Süre: 0.00312 saniye
```

---

## 📊 İstatistik

```bash
mysearch stats
```

```text
İstatistikler
-------------
Benzersiz kelime sayısı : 1250
Toplam referans sayısı  : 4800
İndekslenen dosya sayısı: 42
```

---

## ⏱ Benchmark

```bash
mysearch benchmark login
```

```text
Benchmark modu çalışıyor...

🔎 2 sonuç bulundu [fuzzy]
...
⏱  Süre: 0.00124 saniye
```

---

## 🔄 Ripgrep Fallback

Aranan kelime indekste bulunamazsa program otomatik olarak ripgrep'e düşer:

```text
❌ 'xyzabc' için indekste sonuç bulunamadı.
ripgrep ile canlı arama yapılıyor...
```

ripgrep kurulu değilse program çökmez, düzgün bir hata mesajı gösterir.

---

## 🧪 Birim Testler

```bash
pytest test_mysearch.py -v
```

Test paketi şunları kapsar: `normalize()`, `process_file()`, `build_index()`, `read_line()`, `highlight()`

---

## 🛠 Kullanılan Teknolojiler

- **Python 3.8+**
- **RapidFuzz** — fuzzy eşleştirme
- **Colorama** — renkli terminal çıktısı
- **pytest** — birim testler
- **ThreadPoolExecutor** — paralel indeksleme
- **Ripgrep** — fallback arama (opsiyonel)

---

## 👨‍💻 Geliştirici

**İbrahim Uluer**
