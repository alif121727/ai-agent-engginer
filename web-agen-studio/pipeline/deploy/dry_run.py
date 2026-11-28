"""Deploy dry-run: periksa artefak, pindai rahasia, tulis manifest. Tanpa upload.

Keluar dengan kode 1 kalau menemukan pola rahasia, supaya CI berhenti sebelum
ada yang terkirim.
"""
import argparse
import hashlib
import json
import os
import re

POLA = [
    ("openai", re.compile(r"sk-[A-Za-z0-9_\-]{20,}")),
    ("github", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("google", re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("aws", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("kunci-privat", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("token-bearer", re.compile(r"Bearer\s+[A-Za-z0-9\-_\.]{24,}")),
]
TEKS = (".html", ".js", ".css", ".json", ".md", ".txt", ".svg")


def pindai(folder: str) -> list:
    temuan = []
    for akar, _d, berkas in os.walk(folder):
        for nama in berkas:
            if not nama.endswith(TEKS):
                continue
            jalur = os.path.join(akar, nama)
            try:
                isi = open(jalur, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for label, pola in POLA:
                if pola.search(isi):
                    temuan.append({"berkas": jalur, "pola": label})
    return temuan


def manifest(folder: str) -> dict:
    berkas = []
    for akar, _d, nama_nama in os.walk(folder):
        for nama in nama_nama:
            jalur = os.path.join(akar, nama)
            h = hashlib.sha1(open(jalur, "rb").read()).hexdigest()[:16]
            berkas.append({"path": os.path.relpath(jalur, folder),
                           "bytes": os.path.getsize(jalur), "sha1": h})
    berkas.sort(key=lambda b: b["path"])
    return {"folder": folder, "jumlah": len(berkas),
            "total_bytes": sum(b["bytes"] for b in berkas), "berkas": berkas}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="dist")
    a = ap.parse_args()
    if not os.path.isdir(a.folder):
        raise SystemExit(f"{a.folder} belum ada; jalankan build lebih dulu")
    rahasia = pindai(a.folder)
    man = manifest(a.folder)
    os.makedirs("logs", exist_ok=True)
    with open("logs/deploy-manifest.json", "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    print(f"[deploy] dry-run: {man['jumlah']} berkas, {man['total_bytes']/1e6:.1f} MB")
    print(f"[deploy] rahasia ditemukan: {len(rahasia)}")
    if rahasia:
        for t in rahasia:
            print(f"  - {t['berkas']}: {t['pola']}")
        raise SystemExit(1)
    print("[deploy] manifest: logs/deploy-manifest.json (belum ada yang diunggah)")


if __name__ == "__main__":
    main()
