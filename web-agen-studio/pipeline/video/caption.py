"""Teks di layar: satu baris per segmen waktu, plus tagline di penutup.

Teks dibaca dari data/tagline.json supaya bisa diganti tanpa menyentuh kode.
Kalau berkasnya tidak ada, video tetap dirender tanpa teks (tidak mengarang).
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_cache: dict = {}


def _muat(root: str) -> dict:
    if root in _cache:
        return _cache[root]
    jalur = os.path.join(root, "data", "tagline.json")
    data = {}
    if os.path.exists(jalur):
        try:
            with open(jalur, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
    _cache[root] = data
    return data


def _detik(rentang: str) -> tuple:
    """"6-12" -> (6.0, 12.0)."""
    try:
        a, b = rentang.split("-")
        return float(a), float(b)
    except (ValueError, AttributeError):
        return 0.0, 0.0


def _font(ukuran: int):
    try:
        return ImageFont.truetype(FONT_BOLD, ukuran)
    except OSError:
        return ImageFont.load_default()


def draw(pil: Image.Image, t: float, dur: float, root: str = ".") -> None:
    """Gambar teks aktif ke gambar RGBA. Dipanggil sekali per frame."""
    data = _muat(root)
    if not data:
        return
    W, H = pil.size
    d = ImageDraw.Draw(pil)

    for item in data.get("scene", []):
        mulai, selesai = _detik(item.get("t", ""))
        if not (mulai <= t < selesai):
            continue
        teks = item.get("teks", "").strip()
        if not teks:
            continue
        # Muncul 0,35 dtk, hilang 0,3 dtk terakhir segmen.
        alfa = min(1.0, (t - mulai) / 0.35, max(0.0, (selesai - t) / 0.30))
        if alfa <= 0.0:
            continue
        ukuran = max(18, int(H * 0.031))
        font = _font(ukuran)
        x, y = int(W * 0.075), int(H * 0.845)
        # Bayangan tipis supaya teks tetap terbaca di atas aspal terang.
        d.text((x + 2, y + 2), teks, font=font, fill=(0, 0, 0, int(150 * alfa)))
        d.text((x, y), teks, font=font, fill=(238, 236, 228, int(235 * alfa)))
        # Garis aksen kecil: menandai ini overlay, bukan bagian jalan.
        d.rectangle([x, y - int(H * 0.014), x + int(ukuran * 1.6), y - int(H * 0.010)],
                    fill=(212, 245, 60, int(200 * alfa)))

    tagline = (data.get("tagline") or "").strip()
    sisa = dur - t
    if tagline and sisa < 4.2:
        alfa = min(1.0, max(0.0, (4.2 - sisa) / 0.9)) * min(1.0, max(0.0, sisa / 1.1))
        if alfa > 0:
            ukuran = max(22, int(H * 0.040))
            font = _font(ukuran)
            kotak = d.textbbox((0, 0), tagline, font=font)
            x = (W - (kotak[2] - kotak[0])) // 2
            y = int(H * 0.80)
            d.text((x + 2, y + 2), tagline, font=font, fill=(0, 0, 0, int(160 * alfa)))
            d.text((x, y), tagline, font=font, fill=(246, 244, 236, int(240 * alfa)))
