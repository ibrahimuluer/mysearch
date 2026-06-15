import sys
import json
from indexer import build_index
from search import search_word

HELP_TEXT = """
mysearch - Hızlı dosya arama aracı
-----------------------------------
Kullanım:
  mysearch index               -> Mevcut dizini indeksle
  mysearch stats               -> İndeks istatistiklerini göster
  mysearch benchmark <kelime>  -> Arama süresini ölç
  mysearch <kelime> [seçenekler]

Seçenekler:
  --exact       Tam eşleşme (fuzzy kapalı)
  --no-fuzzy    Tam eşleşme (--exact ile aynı)
  --regex       Regex ile arama (indeks yerine dosyaları doğrudan tarar)
  -i            Büyük/küçük harf duyarsız (varsayılan zaten duyarsız)
  --top N       En fazla N sonuç göster (varsayılan: 20)

Örnekler:
  mysearch login
  mysearch login --exact
  mysearch login --top 5
  mysearch "log.*n" --regex
"""

def main():
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        print(HELP_TEXT)
        return

    command = args[0]

    if command == "index":
        target = args[1] if len(args) > 1 else "."
        build_index(target)

    elif command == "stats":
        try:
            with open("cache.json", "r", encoding="utf-8") as f:
                index = json.load(f)
            unique_words = len(index)
            total_refs = sum(len(v) for v in index.values())
            all_files = set()
            for locs in index.values():
                for loc in locs:
                    all_files.add(loc["file"])
            print("\nİstatistikler")
            print("-------------")
            print(f"Benzersiz kelime sayısı : {unique_words}")
            print(f"Toplam referans sayısı  : {total_refs}")
            print(f"İndekslenen dosya sayısı: {len(all_files)}")
        except FileNotFoundError:
            print("Hata: cache.json bulunamadı. Önce indeks oluştur:")
            print("  python main.py index")
        except json.JSONDecodeError as e:
            print(f"Hata: cache.json bozuk — {e}")

    elif command == "benchmark":
        if len(args) < 2:
            print("Kullanım: python main.py benchmark <kelime>")
            return
        print("Benchmark modu çalışıyor...\n")
        flags = parse_flags(args[2:])
        search_word(args[1], **flags)

    else:
        flags = parse_flags(args[1:])
        search_word(command, **flags)


def parse_flags(args):
    flags = {
        "fuzzy": True,
        "top": 20,
        "regex": False,
    }
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in ("--exact", "--no-fuzzy"):
            flags["fuzzy"] = False
        elif arg == "--regex":
            flags["regex"] = True
        elif arg == "--top" and i + 1 < len(args):
            try:
                flags["top"] = int(args[i + 1])
                i += 1
            except ValueError:
                print(f"Uyarı: --top için geçersiz değer '{args[i+1]}', varsayılan 20 kullanılıyor.")
        i += 1
    return flags


if __name__ == "__main__":
    main()