import os
import re
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

INDEX_FILE = "cache.json"

SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", ".mypy_cache"}
SKIP_FILES = {"cache.json"}

# Kelimeyi temizle: noktalama işaretlerini kaldır, küçük harfe çevir
def normalize(word):
    return re.sub(r"[^\w]", "", word).lower()


def process_file(path):
    """
    Dosyadaki her kelimenin hangi satırlarda geçtiğini döndürür.
    Dönen yapı: { "kelime": [{"file": path, "line": N}, ...] }
    """
    local_index = {}
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            for line_num, line in enumerate(f, start=1):
                for raw_word in line.split():
                    word = normalize(raw_word)
                    if not word:
                        continue
                    if word not in local_index:
                        local_index[word] = []
                    # Aynı satırı tekrar ekleme
                    entry = {"file": path, "line": line_num}
                    if entry not in local_index[word]:
                        local_index[word].append(entry)
    except OSError as e:
        print(f"Uyarı: '{path}' okunamadı — {e}")
    return local_index


def build_index(root_dir):
    all_files = []
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for file in files:
            if file in SKIP_FILES:
                continue
            path = os.path.join(root, file)
            all_files.append(path)

    if not all_files:
        print("Uyarı: İndekslenecek dosya bulunamadı.")
        return

    final_index = {}
    completed = 0

    with ThreadPoolExecutor() as executor:
        future_to_path = {executor.submit(process_file, p): p for p in all_files}
        for future in as_completed(future_to_path):
            completed += 1
            print(f"\r  İlerleme: {completed}/{len(all_files)} dosya", end="", flush=True)
            try:
                local_index = future.result()
            except Exception as e:
                path = future_to_path[future]
                print(f"\nUyarı: '{path}' işlenirken hata — {e}")
                continue

            for word, entries in local_index.items():
                if word not in final_index:
                    final_index[word] = []
                for entry in entries:
                    if entry not in final_index[word]:
                        final_index[word].append(entry)

    print()  # ilerleme satırını kapat

    try:
        with open(INDEX_FILE, "w", encoding="utf-8") as f:
            json.dump(final_index, f, ensure_ascii=False)
        print(f"İndeks oluşturuldu: {len(final_index)} benzersiz kelime, {len(all_files)} dosya.")
    except OSError as e:
        print(f"Hata: İndeks dosyası yazılamadı — {e}")