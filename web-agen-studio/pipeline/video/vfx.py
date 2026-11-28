"""Kabut ban dengan siklus hidup: lahir, terbawa, menguap.

Kontrak VFX dipakai di sini karena efek yang tidak punya akhir — alpha tidak
pernah turun ke nol — terlihat seperti tempelan yang membeku sampai klip habis:

- sumber  : titik sentuh ban belakang (x = hero_x +/- 0,5..0,95 m, z = -1,05),
- bahan   : butir air halus, gradasi radial lembut, bukan lingkaran keras,
- arah    : ke belakang (turun di layar) dan ke luar dari lajur ban,
- cahaya  : memutih saat lampu rem menyala, netral saat tidak,
- akhir   : umur maksimum 0,95 dtk dan alpha turun ke nol tepat di umurnya.

Satu percobaan streak lensa pernah dibuat di sini dan dibuang setelah dilihat:
garisnya terbaca sebagai goresan film di langit, bukan sebagai kilau optik.
"""
import functools

import numpy as np
from PIL import Image

UMUR_MIN, UMUR_MAKS = 0.45, 0.95
BUTIR_PER_FRAME = 8
Z_BAN = -1.05
Y_BAN = 0.06


@functools.lru_cache(maxsize=8)
def _butir(r: int) -> Image.Image:
    r = max(1, int(r))
    y, x = np.mgrid[0:2 * r, 0:2 * r].astype(np.float32)
    d = np.sqrt((x - r + 0.5) ** 2 + (y - r + 0.5) ** 2) / r
    return Image.fromarray((np.clip(1.0 - d, 0.0, 1.0) ** 2.2 * 255).astype(np.uint8), "L")


def _project(cam, x: float, y: float, z: float):
    sx, sy, fwd = cam.project(np.array([[x, y, z]], dtype=np.float32))
    if fwd[0] <= 0.4:
        return None
    return float(sx[0]), float(sy[0])


def alfa(umur: float, hidup: float) -> float:
    """0..1: naik cepat di 50 ms pertama, lalu turun ke nol tepat di `hidup`."""
    if umur <= 0.0 or umur >= hidup:
        return 0.0
    return min(1.0, umur / 0.05) * (1.0 - umur / hidup) ** 1.9


def butir_aktif(cam, hero_x: float, index: int, fps: int, ukuran: tuple,
                kecepatan: float = 1.0) -> list:
    """Butir yang terlihat di frame `index` sebagai (px, py, r, alfa 0..255)."""
    if kecepatan < 0.12:
        return []
    W, H = ukuran
    skala = H / 1080.0
    keluar = []
    for j in range(int(round(UMUR_MAKS * fps)) + 1):
        lahir = index - j
        if lahir < 0:
            break
        umur = j / fps
        rng = np.random.default_rng(9000 + lahir)
        for _ in range(BUTIR_PER_FRAME):
            hidup = float(rng.uniform(UMUR_MIN, UMUR_MAKS))
            sisi = -1.0 if rng.random() < 0.5 else 1.0
            x0 = hero_x + sisi * float(rng.uniform(0.50, 0.95))
            titik = _project(cam, x0, Y_BAN, Z_BAN)
            vx = sisi * float(rng.uniform(0.04, 0.13)) * W
            vy = float(rng.uniform(0.14, 0.26)) * H
            puncak = int(alfa(umur, hidup) * 150)
            if titik is None or puncak <= 2:
                continue
            sx, sy = titik
            keluar.append((sx + vx * umur * kecepatan,
                           sy + vy * umur * kecepatan - 0.02 * H * umur,
                           (6.0 + 72.0 * umur) * skala * (0.8 + 0.4 * kecepatan),
                           puncak))
    return keluar


def semburan(pil: Image.Image, cam, hero_x: float, index: int, fps: int,
             brake: bool = False, kecepatan: float = 1.0) -> None:
    warna = (255, 170, 140, 255) if brake else (232, 226, 214, 255)
    for px, py, r, puncak in butir_aktif(cam, hero_x, index, fps, pil.size, kecepatan):
        sprite = _butir(max(2, int(round(r))))
        mask = sprite if puncak >= 255 else sprite.point(lambda v: v * puncak // 255)
        pil.paste(warna, (int(px - r), int(py - r)), mask)
