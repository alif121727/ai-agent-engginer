"""Efek dengan siklus hidup: terbentuk, bergerak, lalu menghilang.

Kontrak VFX dipakai untuk tiap efek di sini — sumber, bahan, arah, interaksi
cahaya, akhir — karena efek yang tidak punya akhir (alpha tidak pernah turun
ke nol) terlihat seperti tempelan yang membeku sampai klip habis.

`semburan` : kabut dari ban belakang. Sumber = titik sentuh ban; bahan = butir
air halus; arah = menyebar ke belakang dan ke luar; cahaya = lampu rem dan
lampu jalan; akhir = menguap dalam < 0,9 dtk, alpha turun ke nol.

`kilau`    : garis cahaya dari titik hilang yang menyala saat kecepatan
memuncak lalu padam sebelum tagline. Sumber = lampu kota di kejauhan;
bahan = streak lensa; arah = menjauh dari titik hilang; akhir = padam total.
"""
import functools
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

UMUR_MIN, UMUR_MAKS = 0.45, 0.95
BUTIR_PER_FRAME = 8


@functools.lru_cache(maxsize=8)
def _butir(r: int) -> Image.Image:
    """Butir kabut: gradasi radial lembut. Lingkaran keras terlihat seperti
    lampu, bukan uap air."""
    r = max(1, int(r))
    y, x = np.mgrid[0:2 * r, 0:2 * r].astype(np.float32)
    d = np.sqrt((x - r + 0.5) ** 2 + (y - r + 0.5) ** 2) / r
    a = np.clip(1.0 - d, 0.0, 1.0) ** 2.2
    return Image.fromarray((a * 255).astype(np.uint8), "L")


def _project(cam, x: float, y: float, z: float):
    sx, sy, fwd = cam.project(np.array([[x, y, z]], dtype=np.float32))
    if fwd[0] <= 0.4:
        return None
    return float(sx[0]), float(sy[0]), float(fwd[0])


def semburan(pil: Image.Image, cam, hero_x: float, index: int, fps: int,
             brake: bool = False, kecepatan: float = 1.0) -> None:
    """Kabut ban belakang: butir lahir di titik ban, terbawa ke belakang, menguap."""
    if kecepatan < 0.12:
        return
    H = pil.size[1]
    skala = H / 1080.0
    jendela = int(round(UMUR_MAKS * fps)) + 1
    for j in range(jendela):
        lahir = index - j
        if lahir < 0:
            break
        umur = j / fps
        if umur > UMUR_MAKS:
            continue
        rng = np.random.default_rng(9000 + lahir)
        for _ in range(BUTIR_PER_FRAME):
            hidup = float(rng.uniform(UMUR_MIN, UMUR_MAKS))
            if umur > hidup:
                continue
            sisi = -1.0 if rng.random() < 0.5 else 1.0
            x0 = hero_x + sisi * float(rng.uniform(0.50, 0.95))
            titik = _project(cam, x0, 0.06, -1.05)
            if titik is None:
                continue
            sx, sy, _ = titik
            vx = sisi * float(rng.uniform(0.04, 0.13)) * pil.size[0]
            vy = float(rng.uniform(0.14, 0.26)) * H
            px = sx + vx * umur * kecepatan
            py = sy + vy * umur * kecepatan - 0.02 * H * umur
            r = (6.0 + 72.0 * umur) * skala * (0.8 + 0.4 * kecepatan)
            # Alpha naik cepat lalu turun ke nol: tanpa ini kabut menempel diam.
            naik = min(1.0, umur / 0.05)
            kuat = naik * (1.0 - umur / hidup) ** 1.9
            puncak = int(kuat * 150)
            if puncak <= 2:
                continue
            sprite = _butir(max(2, int(round(r))))
            mask = sprite if puncak >= 255 else sprite.point(lambda v: v * puncak // 255)
            warna = (255, 170, 140, 255) if brake else (232, 226, 214, 255)
            pil.paste(warna, (int(px - r), int(py - r)), mask)


def _selubung(t: float, t0: float, t1: float, naik: float = 1.2, turun: float = 2.0) -> float:
    """0 di luar jendela, 1 di tengah: memaksa efek punya akhir yang jelas."""
    if t <= t0 or t >= t1:
        return 0.0
    a = min(1.0, (t - t0) / max(1e-3, naik))
    b = min(1.0, (t1 - t) / max(1e-3, turun))
    return float(np.clip(min(a, b), 0.0, 1.0))


def kilau(frame: np.ndarray, cam, t: float, dur: float, biji: int = 0) -> np.ndarray:
    """Streak lensa dari titik hilang; menyala saat laju memuncak, padam di akhir."""
    t0, t1 = 0.42 * dur, 0.88 * dur
    env = _selubung(t, t0, t1)
    if env <= 0.0:
        return frame
    H, W = frame.shape[:2]
    cx = cam.cx
    hy = cam.horizon()
    rng = np.random.default_rng(4242 + biji)
    lapisan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lapisan)
    for _ in range(16):
        sudut = float(rng.uniform(0, 2 * math.pi))
        mulai = float(rng.uniform(0.05, 0.30)) * W
        panjang = float(rng.uniform(0.06, 0.20)) * W * (0.7 + 0.5 * env)
        tebal = int(max(1, round(rng.uniform(1.0, 2.6) * H / 1080)))
        x0 = cx + math.cos(sudut) * mulai
        y0 = hy + math.sin(sudut) * mulai * (H / W)
        x1 = cx + math.cos(sudut) * (mulai + panjang)
        y1 = hy + math.sin(sudut) * (mulai + panjang) * (H / W)
        a = int(56 * env * float(rng.uniform(0.35, 1.0)))
        d.line([(x0, y0), (x1, y1)], fill=(255, 232, 196, a), width=tebal)
    lapisan = lapisan.filter(ImageFilter.GaussianBlur(2.2))
    return frame + np.asarray(lapisan, dtype=np.float32)[:, :, :3] * 0.55
