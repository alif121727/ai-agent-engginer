"""Audit halaman statis: skor 0-100 per kategori, dari pemeriksaan nyata.

Kategori: struktur, aksesibilitas, aset, kinerja. Skor = persen pemeriksaan
yang lulus di kategori itu. Tidak ada angka yang ditulis tangan.

Jalankan: python3 pipeline/qa/audit_site.py [--dir ui]
Hasil: logs/qa-report.json + logs/qa-report.md
"""
import argparse
import json
import os
import re

HTML = ("index.html", "kantor-4-ruang.html")


def _baca(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def _kontras(a: str, b: str) -> float:
    def luma(h: str) -> float:
        h = h.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        r, g, bl = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(bl)

    x, y = luma(a) + 0.05, luma(b) + 0.05
    return max(x, y) / min(x, y)


def audit(berkas: str) -> dict:
    isi = _baca(berkas)
    folder = os.path.dirname(berkas) or "."
    hasil = {"berkas": berkas, "kategori": {}}

    def catat(kategori: str, nama: str, lulus: bool, bukti: str = "") -> None:
        hasil["kategori"].setdefault(kategori, []).append(
            {"uji": nama, "lulus": bool(lulus), "bukti": bukti})

    # --- struktur ---
    catat("struktur", "atribut lang", bool(re.search(r"<html[^>]+lang=", isi)))
    catat("struktur", "judul halaman", "<title>" in isi)
    catat("struktur", "meta viewport", "viewport" in isi)
    catat("struktur", "heading h1", "<h1" in isi)
    id_ = re.findall(r'id="([^"]+)"', isi)
    ganda = {i for i in id_ if id_.count(i) > 1}
    catat("struktur", "id unik", not ganda, ", ".join(sorted(ganda)) if ganda else "")

    # --- aksesibilitas ---
    img = re.findall(r"<img\b[^>]*>", isi)
    tanpa_alt = [t for t in img if "alt=" not in t]
    catat("aksesibilitas", "semua <img> punya alt", not tanpa_alt, f"{len(tanpa_alt)} tanpa alt")
    tombol_ikon = re.findall(r"<button\b[^>]*>\s*(?:<svg|✎|⚙)", isi)
    tombol_berlabel = [t for t in tombol_ikon if "aria-label" in t or "title=" in t]
    catat("aksesibilitas", "tombol ikon berlabel", len(tombol_berlabel) == len(tombol_ikon),
          f"{len(tombol_berlabel)}/{len(tombol_ikon)}")
    catat("aksesibilitas", "skip link", "lewati" in isi.lower() or "skip" in isi.lower())
    tokens = {k: v for k, v in re.findall(r"--([\w-]+)\s*:\s*(#[0-9a-fA-F]{3,6})", isi)}
    pasangan = [("bg", "fg"), ("bg", "dim")]
    kontras = []
    for latar, teks in pasangan:
        if latar in tokens and teks in tokens:
            kontras.append(_kontras(tokens[latar], tokens[teks]))
    catat("aksesibilitas", "kontras teks >= 4.5:1", bool(kontras) and min(kontras) >= 4.5,
          ", ".join(f"{c:.2f}:1" for c in kontras))

    # --- aset ---
    rujukan = re.findall(r'(?:src|href)="([^"#:]+)"', isi)
    hilang = [r for r in rujukan if not r.startswith("data:")
              and not os.path.exists(os.path.join(folder, r))]
    catat("aset", "semua rujukan lokal ada", not hilang,
          ", ".join(hilang[:4]) if hilang else f"{len(rujukan)} rujukan")
    catat("aset", "tanpa http:// campuran", "http://" not in isi)
    catat("aset", "tanpa javascript: di href", "javascript:" not in isi)

    # --- kinerja ---
    ukuran = os.path.getsize(berkas)
    catat("kinerja", "halaman < 200 KB", ukuran < 200_000, f"{ukuran/1024:.0f} KB")
    skrip_luar = re.findall(r'<script[^>]+src="([^"]+)"', isi)
    catat("kinerja", "tanpa skrip pihak ketiga", not skrip_luar, ", ".join(skrip_luar))
    catat("kinerja", "CSS inline (tanpa render-blocking)", "<link rel=\"stylesheet\"" not in isi)

    skor = {}
    for nama, daftar in hasil["kategori"].items():
        lulus = sum(1 for d in daftar if d["lulus"])
        skor[nama] = round(100 * lulus / len(daftar))
    hasil["skor"] = skor
    hasil["skor_total"] = round(sum(skor.values()) / len(skor))
    return hasil


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="ui")
    a = ap.parse_args()
    laporan = [audit(os.path.join(a.dir, b)) for b in HTML
               if os.path.exists(os.path.join(a.dir, b))]

    os.makedirs("logs", exist_ok=True)
    with open("logs/qa-report.json", "w", encoding="utf-8") as f:
        json.dump(laporan, f, ensure_ascii=False, indent=2)

    baris = ["# Audit halaman", ""]
    for rep in laporan:
        baris.append(f"## {rep['berkas']} — skor total {rep['skor_total']}/100")
        baris.append("")
        baris.append("| Kategori | Skor | Uji gagal |")
        baris.append("|---|---|---|")
        for nama, skor in rep["skor"].items():
            gagal = [d["uji"] for d in rep["kategori"][nama] if not d["lulus"]]
            baris.append(f"| {nama} | {skor} | {', '.join(gagal) or '—'} |")
        baris.append("")
    with open("logs/qa-report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")
    print("\n".join(baris[:8]))


if __name__ == "__main__":
    main()
