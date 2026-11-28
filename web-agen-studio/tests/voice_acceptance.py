"""Uji terima pipeline suara: T11 (WER lima frasa) dan T12 (rantai fallback).

Menjalankan TTS sungguhan lalu memvalidasi hasilnya dengan STT balik.
Kalau WER di atas 10% frasa diulang maksimal 3 kali (sesuai §6.6).
Hasil ditulis ke logs/voice-check.json dan logs/voice-check.md.

Jalankan:  python3 tests/voice_acceptance.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline.voice import tts  # noqa: E402
from pipeline.voice.normalize import normalize  # noqa: E402

FRASA = [
    ("angka", "Video ini berdurasi tiga puluh detik."),
    ("mata-uang", "Harga paketnya Rp1.240.000 per bulan."),
    ("akronim", "AI dan API bekerja dua puluh empat jam."),
    ("campur", "Cek di example.com, lalu klik CTA."),
    ("biasa", "Halo selamat malam ini uji suara bahasa Indonesia."),
]
AMBANG = 0.10
MAKS_ULANG = 3


def satu_frasa(nama: str, teks: str, out_dir: str) -> dict:
    out = os.path.join(out_dir, f"{nama}.mp3")
    percobaan = []
    for i in range(MAKS_ULANG):
        # Percobaan ulang memakai pelafalan lebih lambat (tone "formal"),
        # bukan mengulang masukan yang sama persis.
        tone = "santai" if i == 0 else "formal"
        hasil = tts.synth(teks, out, tone=tone, validate=True)
        nilai = hasil.get("validasi") or {}
        percobaan.append({"tone": tone, "engine": hasil["engine"],
                          "wer": nilai.get("wer"), "stt": nilai.get("teks_stt")})
        if nilai.get("lulus"):
            return {"frasa": nama, "teks": teks, "normal": hasil["teks"],
                    "engine": hasil["engine"], "wer": nilai["wer"],
                    "stt": nilai["teks_stt"], "lulus": True, "percobaan": percobaan}
    return {"frasa": nama, "teks": teks, "lulus": False, "percobaan": percobaan,
            "alasan": f"WER masih di atas {int(AMBANG*100)}% setelah {MAKS_ULANG} percobaan"}


def uji_fallback(out_dir: str) -> dict:
    """Paksa edge-tts lebih dulu; kalau gagal, rantai harus tetap menghasilkan audio."""
    out = os.path.join(out_dir, "fallback.mp3")
    if os.path.exists(out):
        os.remove(out)
    hasil = tts.synth("Uji rantai cadangan.", out, prefer="edge", validate=False)
    return {"diminta": "edge", "dipakai": hasil["engine"], "bytes": hasil["bytes"],
            "berkas_ada": os.path.exists(out),
            "lulus": hasil["engine"] != "edge" and os.path.getsize(out) > 1000}


def main() -> None:
    out_dir = os.path.join("out", "audio", "voice-check")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    frasa = [satu_frasa(nama, teks, out_dir) for nama, teks in FRASA]
    fallback = uji_fallback(out_dir)

    lulus = sum(1 for f in frasa if f["lulus"])
    ringkas = {
        "t11": {"lulus": lulus, "total": len(frasa), "status": lulus == len(frasa)},
        "t12": fallback,
        "frasa": frasa,
        "ambang_wer": AMBANG,
    }
    with open("logs/voice-check.json", "w", encoding="utf-8") as f:
        json.dump(ringkas, f, ensure_ascii=False, indent=2)

    baris = ["# Uji suara (T11, T12)", "",
             f"Ambang WER: {int(AMBANG*100)}% · frasa lulus: {lulus}/{len(frasa)}", "",
             "| Frasa | Engine | WER | Teks STT | Status |", "|---|---|---|---|---|"]
    for f in frasa:
        baris.append(f"| {f['frasa']} | {f['percobaan'][-1]['engine']} | "
                     f"{f['percobaan'][-1]['wer']} | {f['percobaan'][-1]['stt']} | "
                     f"{'lulus' if f['lulus'] else 'GAGAL'} |")
    baris += ["", f"Fallback: diminta `{fallback['diminta']}`, dipakai "
                  f"`{fallback['dipakai']}`, berkas {fallback['bytes']} B — "
                  f"{'lulus' if fallback['lulus'] else 'GAGAL'}."]
    with open("logs/voice-check.md", "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")

    print("\n".join(baris))
    print("T11", "lulus" if ringkas["t11"]["status"] else "GAGAL", "| T12",
          "lulus" if fallback["lulus"] else "GAGAL")
    sys.exit(0 if ringkas["t11"]["status"] and fallback["lulus"] else 1)


if __name__ == "__main__":
    main()
