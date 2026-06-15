"""
mysearch birim testleri
Çalıştırmak için: pytest test_mysearch.py -v
"""

import json
import os
import sys
import tempfile
import pytest

# mysearch klasörünün PATH'te olduğunu varsay
sys.path.insert(0, os.path.dirname(__file__))

from indexer import normalize, process_file, build_index
from search import highlight, read_line


# ─────────────────────────────────────────
# YARDIMCI FONKSİYONLAR
# ─────────────────────────────────────────

def make_temp_file(content, suffix=".txt"):
    """Geçici dosya oluşturur, yolunu döndürür."""
    f = tempfile.NamedTemporaryFile(
        mode="w", suffix=suffix, delete=False, encoding="utf-8"
    )
    f.write(content)
    f.close()
    return f.name


def cleanup(*paths):
    for p in paths:
        try:
            os.remove(p)
        except FileNotFoundError:
            pass


# ─────────────────────────────────────────
# normalize() testleri
# ─────────────────────────────────────────

class TestNormalize:
    def test_kucuk_harf(self):
        assert normalize("LOGIN") == "login"

    def test_noktalama_temizleme(self):
        assert normalize("login!") == "login"
        assert normalize("hello,") == "hello"
        assert normalize("world.") == "world"

    def test_tire_temizleme(self):
        assert normalize("self-hosted") == "selfhosted"

    def test_bos_string(self):
        assert normalize("") == ""

    def test_sadece_noktalama(self):
        assert normalize("!!!") == ""

    def test_rakam_korunur(self):
        assert normalize("python3") == "python3"


# ─────────────────────────────────────────
# process_file() testleri
# ─────────────────────────────────────────

class TestProcessFile:
    def test_kelime_bulunuyor(self):
        path = make_temp_file("login python search\n")
        try:
            result = process_file(path)
            assert "login" in result
            assert "python" in result
            assert "search" in result
        finally:
            cleanup(path)

    def test_satir_numarasi_dogru(self):
        path = make_temp_file("birinci satir\nikinci satir\nucuncu satir\n")
        try:
            result = process_file(path)
            satirlar = [e["line"] for e in result["birinci"]]
            assert 1 in satirlar
            satirlar2 = [e["line"] for e in result["ikinci"]]
            assert 2 in satirlar2
        finally:
            cleanup(path)

    def test_noktalama_ayrismasi(self):
        path = make_temp_file("login! login, login.\n")
        try:
            result = process_file(path)
            # Hepsi "login" olarak normalleşmeli, aynı satırda
            assert "login" in result
            assert result["login"][0]["line"] == 1
        finally:
            cleanup(path)

    def test_bos_dosya(self):
        path = make_temp_file("")
        try:
            result = process_file(path)
            assert result == {}
        finally:
            cleanup(path)

    def test_olmayan_dosya(self):
        # Hata vermemeli, boş dict dönmeli
        result = process_file("/bu/dosya/yoktur_xyz.txt")
        assert result == {}

    def test_tekrar_eden_kelime_tek_entry(self):
        path = make_temp_file("login login login\n")
        try:
            result = process_file(path)
            # Aynı satır birden fazla kez eklenmemeli
            entries = result.get("login", [])
            satirlar = [e["line"] for e in entries]
            assert satirlar.count(1) == 1
        finally:
            cleanup(path)


# ─────────────────────────────────────────
# build_index() testleri
# ─────────────────────────────────────────

class TestBuildIndex:
    def test_indeks_olusturuluyor(self, tmp_path):
        # Geçici dizinde iki dosya oluştur
        (tmp_path / "a.txt").write_text("hello world\n", encoding="utf-8")
        (tmp_path / "b.txt").write_text("hello python\n", encoding="utf-8")

        index_path = tmp_path / "cache.json"
        original_dir = os.getcwd()
        os.chdir(tmp_path)
        try:
            build_index(str(tmp_path))
            assert index_path.exists()
            with open(index_path, encoding="utf-8") as f:
                index = json.load(f)
            assert "hello" in index
            assert "world" in index
            assert "python" in index
        finally:
            os.chdir(original_dir)

    def test_iki_dosyada_ayni_kelime(self, tmp_path):
        (tmp_path / "x.txt").write_text("login\n", encoding="utf-8")
        (tmp_path / "y.txt").write_text("login\n", encoding="utf-8")

        original_dir = os.getcwd()
        os.chdir(tmp_path)
        try:
            build_index(str(tmp_path))
            with open(tmp_path / "cache.json", encoding="utf-8") as f:
                index = json.load(f)
            dosyalar = [e["file"] for e in index["login"]]
            assert len(dosyalar) == 2
        finally:
            os.chdir(original_dir)

    def test_bos_dizin(self, tmp_path):
        original_dir = os.getcwd()
        os.chdir(tmp_path)
        try:
            # Hata fırlatmamalı
            build_index(str(tmp_path))
        finally:
            os.chdir(original_dir)


# ─────────────────────────────────────────
# read_line() testleri
# ─────────────────────────────────────────

class TestReadLine:
    def test_dogru_satir_okunuyor(self):
        path = make_temp_file("birinci\nikinci\nucuncu\n")
        try:
            assert read_line(path, 1) == "birinci"
            assert read_line(path, 2) == "ikinci"
            assert read_line(path, 3) == "ucuncu"
        finally:
            cleanup(path)

    def test_olmayan_satir_none(self):
        path = make_temp_file("tek satir\n")
        try:
            assert read_line(path, 99) is None
        finally:
            cleanup(path)

    def test_olmayan_dosya_none(self):
        assert read_line("/bu/dosya/yoktur_xyz.txt", 1) is None


# ─────────────────────────────────────────
# highlight() testleri
# ─────────────────────────────────────────

class TestHighlight:
    def test_kelime_vurgulanıyor(self):
        result = highlight("login python login", "login")
        # Vurgulanan metin ANSI kodu içermeli
        assert "login" in result
        assert "\033[" in result  # ANSI escape kodu

    def test_buyuk_kucuk_harf_duyarsiz(self):
        result = highlight("LOGIN python", "login")
        assert "\033[" in result

    def test_eslesme_yoksa_degismez(self):
        line = "python search engine"
        result = highlight(line, "login")
        # ANSI kodu eklenmemeli
        assert result == line

    def test_gecersiz_regex_satirı_bozmuyor(self):
        # Geçersiz regex verilirse orijinal satır dönmeli
        result = highlight("hello world", "[invalid", is_regex=True)
        assert result == "hello world"
