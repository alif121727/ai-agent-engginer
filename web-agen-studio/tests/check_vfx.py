"""Gerbang VFX: efek harus hidup, bergerak, dan mati pada waktunya.

Yang diperiksa, dan alasannya:

1. `_selubung` nol di luar jendela -> efek tidak muncul sebelum waktunya dan
   benar-benar padam di akhir klip.
2. `kilau` mengembalikan frame identik saat jendelanya lewat -> tidak ada
   streak yang membeku sampai tagline.
3. Kabut ban terlihat di tengah klip: selisih piksel dengan render tanpa VFX
   melewati ambang, dan selisih itu lokal (bukan lapisan penuh frame).
4. Kabut bergerak: peta selisih 1 detik kemudian berbeda dari sebelumnya. Efek
   yang digambar sekali lalu menetap akan punya peta selisih yang sama.
5. Efek tidak menumpuk: kontribusi di frame terakhir tidak lebih besar dari
   frame tengah. Kabut memang masih ada selama mobil masih bergerak — yang
   wajib berhenti adalah streak lensa, dan itu diperiksa terpisah.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, ".")

from pipeline.video import vfx  # noqa: E402
from pipeline.video.scenes import SceneGraph  # noqa: E402

MODEL = {"color": "#d63a3a"}
W, H, FPS, DUR = 640, 360, 30, 30.0
AMBANG_HADIR = 0.5
AMBANG_LOKAL = 0.25
AMBANG_BERGERAK = 1.0


class _CamPalsu:
    """Titik di depan kamera selalu jatuh di tengah-bawah frame."""

    cx, cy = W / 2.0, H / 2.0

    def project(self, pts):
        n = len(pts)
        return (np.full(n, W / 2.0), np.full(n, H * 0.80), np.full(n, 6.0))

    def horizon(self):
        return H * 0.42


def _band(arr: np.ndarray) -> np.ndarray:
    """Daerah kabut ban: bawah-tengah frame, tempat ban belakang berada."""
    return arr[int(H * 0.50):int(H * 0.98), int(W * 0.30):int(W * 0.70)]


def uji_selubung_kilau(hasil: dict, gagal: list) -> None:
    env = [vfx._selubung(t, 12.6, 26.4) for t in (0.0, 12.0, 19.0, 26.4, 29.0)]
    hasil["selubung"] = env
    if any(v != 0.0 for v in (env[0], env[1], env[3], env[4])):
        gagal.append("selubung bocor di luar jendela")
    if env[2] <= 0.0:
        gagal.append("selubung tidak menyala di tengah jendela")

    kosong = np.full((H, W, 3), 20.0, dtype=np.float32)
    cam = _CamPalsu()
    padam = vfx.kilau(kosong.copy(), cam, 0.98 * DUR, DUR, biji=7)
    hidup = vfx.kilau(kosong.copy(), cam, 0.60 * DUR, DUR, biji=7)
    hasil["kilau"] = {"padam_maks": round(float(np.abs(padam - kosong).max()), 3),
                      "hidup_maks": round(float(np.abs(hidup - kosong).max()), 3)}
    if hasil["kilau"]["padam_maks"] != 0.0:
        gagal.append("kilau masih menyala setelah jendelanya lewat")
    if hasil["kilau"]["hidup_maks"] <= 1.0:
        gagal.append("kilau tidak terlihat di tengah klip")


def render_berpasangan(indeks: list) -> dict:
    """Render indeks sama dengan dan tanpa VFX.

    Grain memakai rng yang dibagi antar frame, jadi urutan render harus sama
    pada kedua SceneGraph supaya selisihnya murni berasal dari efek.
    """
    nyala = SceneGraph(MODEL, [], W, H, FPS, DUR, vfx_on=True)
    mati = SceneGraph(MODEL, [], W, H, FPS, DUR, vfx_on=False)
    peta = {}
    for i in indeks:
        a = nyala.render_frame(i).astype(np.float32)
        b = mati.render_frame(i).astype(np.float32)
        peta[i] = np.abs(a - b)
    return peta


def uji_integrasi(hasil: dict, gagal: list) -> None:
    peta = render_berpasangan([300, 330, 540, 885])
    hasil["integrasi"] = {i: {"seluruh": round(float(d.mean()), 3),
                              "pita": round(float(_band(d).mean()), 3),
                              "luas": round(float((d > 3.0).mean()), 3)}
                          for i, d in peta.items()}

    for i in (300, 330, 540):
        if hasil["integrasi"][i]["seluruh"] < AMBANG_HADIR:
            gagal.append(f"kabut ban tidak terlihat di frame {i}")
        if hasil["integrasi"][i]["luas"] > AMBANG_LOKAL:
            gagal.append(f"efek di frame {i} menutupi seluruh frame")

    gerak = float(np.abs(_band(peta[300]) - _band(peta[330])).mean())
    hasil["bergerak"] = round(gerak, 3)
    if gerak < AMBANG_BERGERAK:
        gagal.append("peta efek tidak berubah antar detik: efek membeku")

    akhir = hasil["integrasi"][885]["seluruh"]
    tengah = hasil["integrasi"][540]["seluruh"]
    hasil["akhir_vs_tengah"] = [akhir, tengah]
    if akhir > tengah:
        gagal.append("kontribusi efek menumpuk sampai frame terakhir")


def main() -> None:
    hasil: dict = {}
    gagal: list = []
    uji_selubung_kilau(hasil, gagal)
    uji_integrasi(hasil, gagal)
    hasil["gagal"] = gagal
    hasil["lulus"] = not gagal
    os.makedirs("logs", exist_ok=True)
    with open("logs/vfx-check.json", "w") as f:
        json.dump(hasil, f, indent=2)
    print(json.dumps(hasil, indent=2))
    if gagal:
        print("!!! VFX gagal:", "; ".join(gagal))
        sys.exit(1)
    print("VFX lulus: kabut hidup, bergerak, dan padam.")


if __name__ == "__main__":
    main()
