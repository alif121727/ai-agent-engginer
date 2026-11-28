"""Bangun dist/ dari ui/ + aset. Tanpa build step wajib: hanya salin + ukur.

Menolak menyalin berkas yang lebih besar dari anggaran (default 8 MB untuk satu
halaman) supaya halaman tidak membengkak tanpa disadari.
"""
import argparse
import os
import shutil

ANGARAN_HALAMAN = 8 * 1024 * 1024

# Media tidak hidup di ui/ (ukurannya besar dan dihasilkan pipeline), jadi
# dist/ harus mengambilnya dari out/ dan logs/ supaya halaman bisa dibuka
# langsung tanpa server lain.
MEDIA = [
    ("out/video/hero.mp4", "hero.mp4"),
    ("out/video/hero-narasi.mp4", "hero-narasi.mp4"),
    ("logs/video-check/detik-4.jpg", "detik-4.jpg"),
    ("logs/video-check/detik-10.jpg", "detik-10.jpg"),
    ("logs/video-check/detik-16.jpg", "detik-16.jpg"),
    ("logs/video-check/detik-25.jpg", "hero-sendirian.jpg"),
    ("logs/video-check/report.json", "report-video.json"),
    ("data/tagline.json", "tagline.json"),
]


def bangun(sumber: str, tujuan: str) -> dict:
    if os.path.isdir(tujuan):
        shutil.rmtree(tujuan)
    os.makedirs(tujuan, exist_ok=True)
    disalin, total = 0, 0
    for akar, _dir, berkas in os.walk(sumber):
        for nama in berkas:
            if nama.startswith(".") or nama.endswith(".tmp"):
                continue
            asal = os.path.join(akar, nama)
            tujuan_berkas = os.path.join(tujuan, os.path.relpath(asal, sumber))
            os.makedirs(os.path.dirname(tujuan_berkas), exist_ok=True)
            shutil.copy2(asal, tujuan_berkas)
            ukuran = os.path.getsize(asal)
            total += ukuran
            disalin += 1
            if nama.endswith(".html") and ukuran > ANGARAN_HALAMAN:
                raise SystemExit(f"{asal} {ukuran/1e6:.1f} MB melewati anggaran halaman")
    # index.html menautkan "kantor.html"; berkas aslinya bernama panjang.
    panjang = os.path.join(tujuan, "kantor-4-ruang.html")
    if os.path.exists(panjang):
        shutil.copy2(panjang, os.path.join(tujuan, "kantor.html"))

    for asal, nama in MEDIA:
        if os.path.exists(asal):
            shutil.copy2(asal, os.path.join(tujuan, nama))
            total += os.path.getsize(asal)
            disalin += 1
    return {"berkas": disalin, "bytes": total, "tujuan": tujuan}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sumber", default="ui")
    ap.add_argument("--tujuan", default="dist")
    a = ap.parse_args()
    hasil = bangun(a.sumber, a.tujuan)
    print(f"[build] {hasil['berkas']} berkas, {hasil['bytes']/1024:.0f} KB -> {hasil['tujuan']}")


if __name__ == "__main__":
    main()
