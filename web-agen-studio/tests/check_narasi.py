"""Bukti narasi benar-benar terdengar di video ber-narasi.

Tiga ukuran, semuanya dari audio hasil, bukan dari `existsSync`:
1. korelasi selubung amplitudo video vs narasi.wav (harus > 0,5);
2. RMS di jendela bicara dibanding video tanpa narasi (harus naik);
3. setiap kalimat dari laporan punya audio di rentang waktunya.
"""
import json
import os
import subprocess
import sys

import numpy as np

FF = "/workspace/tools/bin/ffmpeg" if os.path.exists("/workspace/tools/bin/ffmpeg") else "ffmpeg"


def baca(path: str, sr: int = 16000) -> np.ndarray:
    raw = subprocess.run([FF, "-v", "error", "-i", path, "-f", "f32le", "-ac", "1",
                          "-ar", str(sr), "-"], capture_output=True)
    if not raw.stdout:
        raise RuntimeError(f"gagal membaca {path}")
    return np.frombuffer(raw.stdout, dtype=np.float32).copy()


def selubung(x: np.ndarray, jendela: int = 800) -> np.ndarray:
    n = len(x) // jendela
    return np.sqrt(np.mean(x[: n * jendela].reshape(n, jendela) ** 2, axis=1) + 1e-12)


def rms_db(x: np.ndarray) -> float:
    return 20 * np.log10(float(np.sqrt(np.mean(x ** 2))) + 1e-12)


def main() -> None:
    dasar = "out/video/hero.mp4"
    bernarasi = "out/video/hero-narasi.mp4"
    narasi = "out/audio/narasi/narasi.wav"
    laporan = "out/audio/narasi/laporan.json"
    for p in (dasar, bernarasi, narasi, laporan):
        if not os.path.exists(p):
            sys.exit(f"tidak ada: {p}")

    v = baca(bernarasi)
    n = baca(narasi)
    m = min(len(v), len(n))
    korelasi = float(np.corrcoef(selubung(v[:m]), selubung(n[:m]))[0, 1])

    tanpa = baca(dasar)
    scene = json.load(open(laporan, encoding="utf-8"))
    naik, detail = 0, []
    for s in scene:
        mulai = int(float(str(s["t"]).split("-")[0]) * 16000)
        akhir = min(mulai + int(s["detik"] * 16000), len(v), len(tanpa))
        if akhir <= mulai:
            continue
        d_v = rms_db(v[mulai:akhir])
        d_t = rms_db(tanpa[mulai:akhir])
        detail.append({"scene": s["scene"], "rms_narasi": round(d_v, 1),
                       "rms_tanpa": round(d_t, 1), "naik_db": round(d_v - d_t, 1)})
        naik += 1 if d_v > d_t + 0.5 else 0

    lulus = korelasi > 0.5 and naik == len(detail) and len(detail) == len(scene)
    hasil = {"korelasi_selubung": round(korelasi, 3), "scene_lebih_keras": f"{naik}/{len(detail)}",
             "detail": detail, "lulus": lulus}
    os.makedirs("logs", exist_ok=True)
    json.dump(hasil, open("logs/narasi-check.json", "w"), ensure_ascii=False, indent=2)
    print(json.dumps(hasil, ensure_ascii=False, indent=2))
    sys.exit(0 if lulus else 1)


if __name__ == "__main__":
    main()
