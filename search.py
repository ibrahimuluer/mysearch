import json
import re
import subprocess
import time
from colorama import Fore, Style, init
from rapidfuzz import fuzz

init(autoreset=True)

INDEX_FILE = "cache.json"
FUZZY_THRESHOLD = 78


def load_index():
    try:
        with open(INDEX_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(Fore.RED + "Hata: cache.json bulunamadı. Önce indeks oluştur:")
        print("  python main.py index")
        return None
    except json.JSONDecodeError as e:
        print(Fore.RED + f"Hata: cache.json bozuk — {e}")
        return None


def read_line(path, line_num):
    """Dosyanın belirli bir satırını okur."""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for i, line in enumerate(f, start=1):
                if i == line_num:
                    return line.rstrip()
    except OSError:
        return None
    return None


def highlight(line, pattern_str, is_regex=False):
    """Satır içindeki eşleşmeyi sarı ile vurgular."""
    try:
        flags = re.IGNORECASE
        pat = re.compile(pattern_str if is_regex else re.escape(pattern_str), flags)
        return pat.sub(
            lambda m: Fore.YELLOW + Style.BRIGHT + m.group() + Style.RESET_ALL,
            line
        )
    except re.error:
        return line


def search_regex(pattern, top=20):
    """
    Regex modunda dosyaları canlı olarak tarar (indeks kullanmaz).
    Bu mod her zaman güncel sonuç verir.
    """
    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        print(Fore.RED + f"Hata: Geçersiz regex — {e}")
        return

    index = load_index()
    if index is None:
        return

    # İndeksteki tüm benzersiz dosyaları topla
    all_files = set()
    for entries in index.values():
        for entry in entries:
            all_files.add(entry["file"])

    results = []  # [(file, line_num, line_content)]
    for file_path in sorted(all_files):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for line_num, line in enumerate(f, start=1):
                    if regex.search(line):
                        results.append((file_path, line_num, line.rstrip()))
        except OSError:
            continue

    total = len(results)
    if not results:
        print(Fore.RED + f"\n❌ '{pattern}' regex için sonuç bulunamadı.")
        return

    print(Fore.GREEN + f"\n🔎 {total} sonuç bulundu [regex]" + (f"  (ilk {top} gösteriliyor)" if total > top else "") + "\n")

    current_file = None
    for file_path, line_num, line_content in results[:top]:
        if file_path != current_file:
            current_file = file_path
            print(Fore.BLUE + Style.BRIGHT + f"── {file_path}")
        highlighted = highlight(line_content, pattern, is_regex=True)
        print(
            Fore.WHITE + f"  {'100':>3}% " +
            Fore.MAGENTA + f"satır {line_num:>4}: " +
            Style.RESET_ALL + highlighted
        )

    if total > top:
        print(Fore.CYAN + f"\n   ... ve {total - top} sonuç daha. --top {total} ile tümünü gör.")


def search_word(word, fuzzy=True, top=20, regex=False):
    start = time.perf_counter()

    # --- Regex modu: indeks yerine dosyaları doğrudan tara ---
    if regex:
        search_regex(word, top=top)
        elapsed = time.perf_counter() - start
        print(Fore.WHITE + f"\n⏱  Süre: {elapsed:.5f} saniye")
        return

    index = load_index()
    if index is None:
        return

    word_lower = word.lower()

    # --- Eşleşen kelimeleri bul ---
    matched_keys = []
    suggestions = []

    for key in index:
        if key == word_lower:
            matched_keys.append((100, key))
        elif key.startswith(word_lower):
            suggestions.append(key)
            if fuzzy:
                matched_keys.append((90, key))
        elif fuzzy:
            score = fuzz.ratio(word_lower, key)
            if score >= FUZZY_THRESHOLD:
                matched_keys.append((score, key))

    matched_keys = sorted(set(matched_keys), reverse=True)

    # --- Öneri listesi ---
    if suggestions:
        print(Fore.CYAN + "\n💡 Benzer kelimeler:")
        for s in suggestions[:5]:
            print(f"   -> {s}")

    if not matched_keys:
        print(Fore.RED + f"\n❌ '{word}' için indekste sonuç bulunamadı.")
        print(Fore.YELLOW + "ripgrep ile canlı arama yapılıyor...\n")
        try:
            result = subprocess.run(
                ["rg", word],
                capture_output=True,
                text=True
            )
            if result.stdout:
                print(result.stdout)
            else:
                print(Fore.RED + "ripgrep da sonuç bulamadı.")
            if result.returncode not in (0, 1):
                print(Fore.RED + f"ripgrep hata döndürdü (kod {result.returncode}): {result.stderr.strip()}")
        except FileNotFoundError:
            print(Fore.RED + "Hata: ripgrep (rg) kurulu değil veya PATH'te bulunamadı.")
        except Exception as e:
            print(Fore.RED + f"ripgrep çalıştırılırken hata oluştu: {e}")
        elapsed = time.perf_counter() - start
        print(Fore.WHITE + f"\n⏱  Süre: {elapsed:.5f} saniye")
        return

    # --- Sonuçları topla ---
    seen = set()
    results = []

    for score, key in matched_keys:
        for entry in index[key]:
            file_path = entry["file"]
            line_num = entry["line"]
            uid = (file_path, line_num)
            if uid not in seen:
                seen.add(uid)
                results.append((score, file_path, line_num, key))

    results.sort(key=lambda x: (-x[0], x[1], x[2]))
    total = len(results)
    shown = results[:top]

    mode_label = "tam eşleşme" if not fuzzy else "fuzzy"
    print(Fore.GREEN + f"\n🔎 {total} sonuç bulundu [{mode_label}]" + (f"  (ilk {top} gösteriliyor)" if total > top else "") + "\n")

    current_file = None
    for score, file_path, line_num, matched_key in shown:
        if file_path != current_file:
            current_file = file_path
            print(Fore.BLUE + Style.BRIGHT + f"── {file_path}")

        line_content = read_line(file_path, line_num)
        if line_content is None:
            line_content = "(satır okunamadı)"
        else:
            line_content = highlight(line_content, word)

        score_tag = f"{score:3.0f}%"
        print(
            Fore.WHITE + f"  {score_tag} " +
            Fore.MAGENTA + f"satır {line_num:>4}: " +
            Style.RESET_ALL + line_content
        )

    if total > top:
        print(Fore.CYAN + f"\n   ... ve {total - top} sonuç daha. --top {total} ile tümünü gör.")

    elapsed = time.perf_counter() - start
    print(Fore.WHITE + f"\n⏱  Süre: {elapsed:.5f} saniye")