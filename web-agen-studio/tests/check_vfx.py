"""Gerbang VFX: kabut harus hidup, bergerak, dan berhenti pada waktunya.

Yang diperiksa, dan alasannya:

1. Siklus hidup butir: alfa nol saat lahir dan nol tepat di umur hidupnya.
   Efek yang alfanya tidak pernah nol akan membeku sampai klip habis.
2. Tidak ada kabut saat mobil diam: efek harus bergantung pada gerak.
3. Kabut terlihat di tengah klip, dan selisihnya dengan render tanpa efek
   bersifat lokal (bukan lapisan yang menutupi seluruh frame).
4. Kabut bergerak: peta selisih 1 dtk kemudian berbeda dari yang sebelumnya.
5. Tidak menumpuk: kontribusi di frame terakhir tidak lebih besar dari frame
   tengah. Kabut memang masih ada selama mobil melaju — yang wajib berhenti
   adalah setiap butir, dan itu dijamin poin 1.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, ".")

from pipeline.video import vfx  # noqa: E402
from pipeline.video.scenes import Camera, SceneGraph  # noqa: E402

MODEL = {"color": "#d63a3a"}
W, H, FPS, DUR = 640, 360, 30, 30.0
AMBANG_HADIR = 0.5
AMBANG_LOKAL = 0.25
AMBANG_BERGERAK = 1.0
BUTIR_MINIMUM = 20


def _band(arr: np.ndarray) -> np.ndarray:
    """Daerah kabut ban: bawah-tengah frame, tempat ban belakang berada."""
    return arr[int(H * 0.50):int(H * 0.98), int(W * 0.30):int(W * 0.70)]


def uji_butir(hasil: dict, gagal: list) -> None:
    siklus = {"umur_0": vfx.alfa(0.0, 0.7),
              "umur_tengah": round(vfx.alfa(0.35, 0.7), 3),
              "umur_habis": vfx.alfa(0.7, 0.7)}
    hasil["siklus_alfa"] = siklus
    if siklus["umur_0"] != 0.0 or siklus["umur_habis"] != 0.0:
        gagal.append("alfa butir tidak nol di awal/akhir umur")
    if siklus["umur_tengah"] <= 0.0:
        gagal.append("butir tidak terlihat di tengah umurnya")

    cam = Camera(1920, 1080)
    cam.x = -0.5
    melaju = vfx.butir_aktif(cam, -3.6, 540, FPS, (1920, 1080), kecepatan=0.9)
    diam = vfx.butir_aktif(cam, -3.6, 540, FPS, (1920, 1080), kecepatan=0.0)
    hasil["butir"] = {"melaju": len(melaju), "diam": len(diam),
                      "alfa_maks": max((b[3] for b in melaju), default=0)}
    if len(melaju) < BUTIR_MINIMUM:
        gagal.append(f"butir terlalu sedikit saat melaju ({len(melaju)})")
    if diam:
        gagal.append("masih ada kabut saat mobil diam")
    if not all(0 < b[3] <= 255 for b in melaju):
        gagal.append("ada butir dengan alfa di luar rentang")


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
    uji_butir(hasil, gagal)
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
    print("VFX lulus: kabut hidup, bergerak, dan butir menguap.")


if __name__ == "__main__":
    main()
