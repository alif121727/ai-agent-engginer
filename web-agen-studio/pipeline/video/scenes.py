"""Scene 3D: kamera di belakang hero, jalan mengecil ke horizon.

Semua posisi dalam meter (X kanan, Y atas, Z maju). Urutan render tiap frame:
langit -> jalan (proyeksi per baris) -> bangunan (kotak 3D, jauh ke dekat) ->
lampu jalan -> mobil lain -> hero -> efek lensa.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import caption
from . import mesh
from . import postfx
from . import traffic
from . import vfx
from .traffic import LANE_W

FOG = np.array([46, 50, 70], dtype=np.float32)
LIGHT = np.array([-0.45, 0.80, -0.40], dtype=np.float32)
LIGHT = LIGHT / np.linalg.norm(LIGHT)
ROAD_HALF = LANE_W * 1.5
DASH_PERIOD, DASH_LEN = 12.0, 4.5


class Camera:
    def __init__(self, w: int, h: int, fov: float = 58.0, height: float = 1.75, pitch: float = 6.8):
        self.w, self.h = w, h
        self.f = (w / 2) / math.tan(math.radians(fov) / 2)
        self.cx, self.cy = w / 2.0, h / 2.0
        self.height = height
        self.pitch = math.radians(pitch)
        self.x = 0.0
        self.z = -10.5

    def project(self, pts: np.ndarray):
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        dx = pts[:, 0] - self.x
        dy = pts[:, 1] - self.height
        dz = pts[:, 2] - self.z
        up = dy * cp + dz * sp
        fwd = -dy * sp + dz * cp
        fwd_safe = np.maximum(fwd, 0.05)
        return self.cx + self.f * dx / fwd_safe, self.cy - self.f * up / fwd_safe, fwd

    def horizon(self) -> float:
        return self.cy - self.f * math.tan(self.pitch)

    def ground_distance(self, rows: np.ndarray) -> np.ndarray:
        """Jarak Z dunia untuk tiap baris layar (baris harus di bawah horizon)."""
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        k = (self.cy - rows) / self.f
        den = sp - k * cp
        den = np.where(np.abs(den) < 1e-4, -1e-4, den)
        dc = self.height * (k * sp + cp) / den
        return dc - self.z


def _fog_mix(color: np.ndarray, dist: float, far: float = 150.0) -> np.ndarray:
    t = 1.0 - math.exp(-dist / far)
    return color * (1 - t) + FOG * t


def _shade(base: np.ndarray, normal: np.ndarray) -> np.ndarray:
    # abs(): winding quad bisa terbalik, dan muka yang menghadap kamera tetap
    # harus kena cahaya. Tanpa ini atap mobil jadi gelap.
    lam = abs(float(normal @ LIGHT))
    return base * (0.44 + 0.72 * lam)


class SceneGraph:
    def __init__(self, model: dict, others: list, width: int, height: int, fps: int, dur: float,
                 root: str = ".", vfx_on: bool = True):
        self.W, self.H = width, height
        self.vfx_on = vfx_on
        self.fps, self.dur = fps, dur
        self.rng = np.random.default_rng(17)
        self.root = root
        self.cam = Camera(width, height)
        # Horizon dulu: langit memakainya sebagai batas gradasi.
        self.horizon = self.cam.horizon()
        self.sky = self._build_sky()
        self.vignette = postfx.vignette(width, height, 0.42)
        self.hero_color = np.array(self._hex(model.get("color", "#d63a3a")), dtype=np.float32)
        palet = ["#8a8f9c", "#b9bec6", "#3b4a63", "#7a4a44", "#2f3a44", "#9aa0a6"]
        self.other_colors = [np.array(self._hex(c), dtype=np.float32) for c in palet]
        self.buildings = self._plan_buildings()
        self.lamps = [(side * 5.8, 22.0 + i * 34.0) for i in range(9) for side in (-1, 1)]
        self.road_noise = self.rng.normal(0, 2.4, size=(height, width, 1)).astype(np.float32)
        # Profil kecepatan ternormalisasi 0..1 untuk audio mesin. Dibangun di
        # awal supaya pemanggil (mis. build_audio) tidak perlu render frame.
        self._timeline = traffic.timeline(dur, fps)
        _v = np.array([st.hero_speed for st in self._timeline], dtype=np.float32)
        self.travel = _v / max(1.0, float(_v.max()))
        self.pool = self._radial((255, 208, 146), (160, 128))
        self.neon_pool = self._radial((255, 255, 255), (128, 72))
        self._travel = 0.0
        self._state = traffic.State(t=0.0, hero_lane=float(traffic.HERO_LANE), cars=[])

    def _speed_profile(self) -> np.ndarray:
        frames = max(1, int(self.dur * self.fps))
        t = np.arange(frames, dtype=np.float32) / self.fps
        v = np.ones(frames, dtype=np.float32)
        naik = t < 3.0
        v[naik] = 0.55 + 0.45 * np.clip(t[naik] / 3.0, 0.0, 1.0)
        turun = t > self.dur - 3.0
        v[turun] = 0.85 - 0.25 * np.clip((t[turun] - (self.dur - 3.0)) / 3.0, 0.0, 1.0)
        return v

    @staticmethod
    def _radial(rgb: tuple, size: tuple) -> Image.Image:
        """Cahaya lampu: inti terang lalu memudar, bukan elips rata."""
        w, h = size
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
        a = np.clip(1.0 - d, 0.0, 1.0) ** 2
        arr = np.zeros((h, w, 4), dtype=np.uint8)
        arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = rgb
        arr[:, :, 3] = (a * 255).astype(np.uint8)
        return Image.fromarray(arr, "RGBA")

    @staticmethod
    def _hex(color: str) -> tuple:
        c = color.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))

    # ---------------- langit ----------------
    def _build_sky(self) -> np.ndarray:
        """Langit malam berlapis: indigo di atas, ungu di tengah, jingga kota di
        horizon. Ditambah awan tipis, bintang, dan bulan."""
        W, H = self.W, self.H
        hz = self.horizon / H
        y = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        top = np.array([2, 3, 9], dtype=np.float32)
        mid = np.array([9, 12, 30], dtype=np.float32)
        low = np.array([26, 22, 46], dtype=np.float32)
        k1 = np.clip(y / max(0.01, hz * 0.55), 0.0, 1.0)
        k2 = np.clip((y - hz * 0.55) / max(0.01, hz * 0.45), 0.0, 1.0)
        grad = top + (mid - top) * k1
        grad = grad + (low - mid) * k2
        sky = np.repeat(grad[:, None, :], W, axis=1).copy()

        # Cahaya kota: pita hangat tepat di atas atap-atap.
        yy = np.arange(H, dtype=np.float32)[:, None]
        band = np.exp(-(((yy - self.horizon) / (H * 0.055)) ** 2)) * (yy > self.horizon - H * 0.16)
        sky += band[:, :, None] * np.array([40, 21, 12], dtype=np.float32)

        xx = np.arange(W, dtype=np.float32)[None, :]
        rng = np.random.default_rng(21)
        for gx, gw, gi in ((0.18, 0.16, 26.0), (0.46, 0.24, 20.0), (0.78, 0.18, 30.0)):
            kolom = np.exp(-(((xx - W * gx) / (W * gw)) ** 2))
            sky += kolom[:, :, None] * band[:, :, None] * np.array([gi, gi * 0.62, gi * 0.34], dtype=np.float32)

        # Awan tipis: beberapa gumpalan gelap bertepi lembut.
        for _ in range(7):
            cx = float(rng.uniform(0, W))
            cy = float(rng.uniform(H * 0.05, max(H * 0.08, self.horizon * 0.75)))
            rx = float(rng.uniform(W * 0.10, W * 0.26))
            ry = rx * float(rng.uniform(0.11, 0.20))
            d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
            awan = np.clip(1.0 - d, 0.0, 1.0) ** 1.6
            sky += awan[:, :, None] * np.array([12, 12, 20], dtype=np.float32)

        mx, my, mr = int(W * 0.74), int(H * 0.11), int(H * 0.040)
        d = np.sqrt((xx - mx) ** 2 + (yy - my) ** 2)
        halo = np.clip(1.0 - d / (mr * 10.0), 0.0, 1.0) ** 3
        sky += halo[:, :, None] * np.array([72, 74, 104], dtype=np.float32)
        disc = d <= mr
        sky[disc] = np.array([246, 243, 226], dtype=np.float32)
        for cx, cy, cr in ((mr * 0.34, -mr * 0.22, mr * 0.2), (-mr * 0.28, mr * 0.3, mr * 0.15)):
            dd = np.sqrt((xx - (mx + cx)) ** 2 + (yy - (my + cy)) ** 2)
            sky[(dd <= cr) & disc] = np.array([226, 222, 202], dtype=np.float32)

        self.stars = [(int(rng.integers(0, W)), int(rng.integers(0, max(2, int(self.horizon * 0.92)))),
                       float(rng.random() * 6.28), float(rng.uniform(0.35, 1.0))) for _ in range(260)]
        return sky

    # ---------------- bangunan ----------------
    def _plan_buildings(self) -> list:
        """Rencana bangunan: warna per jenis (beton, bata, kaca) + tanda neon."""
        rng = np.random.default_rng(9)
        jenis = [
            (np.array([40, 44, 66], dtype=np.float32), "beton"),
            (np.array([50, 36, 40], dtype=np.float32), "bata"),
            (np.array([26, 42, 54], dtype=np.float32), "kaca"),
            (np.array([34, 40, 46], dtype=np.float32), "beton"),
        ]
        neon_palet = [(255, 74, 138), (74, 226, 255), (255, 176, 72), (152, 124, 255)]
        plans = []
        z = 14.0
        while z < 300:
            for side in (-1, 1):
                w = float(rng.uniform(7, 13))
                depth = float(rng.uniform(7, 14))
                h = float(rng.uniform(8, 30)) * (1.0 if rng.random() < 0.78 else 1.45)
                x = side * (10.5 + w / 2 + rng.uniform(0, 6))
                warna, nama = jenis[int(rng.integers(0, len(jenis)))]
                tint = float(rng.uniform(0.50, 0.78))
                neon = None
                if rng.random() < 0.30 and h > 11:
                    neon = {"warna": np.array(neon_palet[int(rng.integers(0, 4))], dtype=np.float32),
                            "y": float(rng.uniform(0.30, 0.72)) * h,
                            "tebal": float(rng.uniform(0.7, 1.6)),
                            "sisi": 1.0 if rng.random() < 0.5 else -1.0}
                plans.append({"x": x, "z": z + float(rng.uniform(-3, 3)), "w": w, "d": depth, "h": h,
                              "base": warna * tint, "jenis": nama, "neon": neon,
                              "atap": bool(rng.random() < 0.55)})
            z += float(rng.uniform(10, 20))
        return plans

    # ---------------- primitif 3D ----------------
    @staticmethod
    def _box_faces(x0, x1, y0, y1, z0, z1):
        return [
            (np.array([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]], dtype=np.float32),
             np.array([0, 0, -1], dtype=np.float32)),
            (np.array([[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], dtype=np.float32),
             np.array([0, 0, 1], dtype=np.float32)),
            (np.array([[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], dtype=np.float32),
             np.array([-1, 0, 0], dtype=np.float32)),
            (np.array([[x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0]], dtype=np.float32),
             np.array([1, 0, 0], dtype=np.float32)),
            (np.array([[x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1]], dtype=np.float32),
             np.array([0, 1, 0], dtype=np.float32)),
        ]

    def _poly(self, draw, corners: np.ndarray, color, normal: np.ndarray) -> None:
        sx, sy, fwd = self.cam.project(corners)
        if np.any(fwd <= 0.35):
            return
        if sx.max() < -60 or sx.min() > self.W + 60 or sy.max() < -60 or sy.min() > self.H + 60:
            return
        draw.polygon(list(zip(sx.tolist(), sy.tolist())),
                     fill=tuple(int(min(255, max(0, c))) for c in color))

    def _draw_box(self, draw, x0, x1, y0, y1, z0, z1, base: np.ndarray) -> None:
        cam = np.array([self.cam.x, self.cam.height, self.cam.z], dtype=np.float32)
        for corners, normal in self._box_faces(x0, x1, y0, y1, z0, z1):
            center = corners.mean(axis=0)
            if float((center - cam) @ normal) >= 0:
                continue
            dist = float(np.linalg.norm(center - cam))
            self._poly(draw, corners, _shade(_fog_mix(base, dist), normal), normal)

    # ---------------- detail kota ----------------
    def _draw_building_extras(self, draw, b: dict, z: float) -> None:
        """Teras, antena, tandon, dan papan neon — yang membuat kota terasa hidup."""
        x0, x1 = b["x"] - b["w"] / 2, b["x"] + b["w"] / 2
        z0, z1 = z - b["d"] / 2, z + b["d"] / 2
        h = b["h"]
        # Teras melintang: garis terang tipis, bukan blok penuh.
        for bagian in (0.62, 0.86):
            y = h * bagian
            self._draw_box(draw, x0 - 0.25, x1 + 0.25, y, y + 0.30, z0 - 0.25, z1 + 0.25,
                           b["base"] * 1.35 + np.array([10, 9, 8], dtype=np.float32))
        if b["atap"] and z < 120:
            # Tandon air + antena tipis di atap.
            tw = min(2.2, b["w"] * 0.22)
            tx = b["x"] + (b["w"] * 0.22)
            self._draw_box(draw, tx - tw / 2, tx + tw / 2, h, h + 1.5, z - b["d"] / 4, z + b["d"] / 4,
                           np.array([58, 54, 52], dtype=np.float32))
            sx, sy, fwd = self.cam.project(np.array([[b["x"] - b["w"] * 0.25, h, z],
                                                     [b["x"] - b["w"] * 0.25, h + 3.4, z]],
                                                    dtype=np.float32))
            if np.all(fwd > 0.6):
                draw.line([(sx[0], sy[0]), (sx[1], sy[1])], fill=(64, 66, 80),
                          width=max(1, int(self.cam.f * 0.06 / fwd[0])))

        neon = b.get("neon")
        if neon and z < 150:
            zn = z0 - 0.10
            papan = np.array([[x0 + 0.5, neon["y"] - 0.35, zn],
                              [x1 - 0.5, neon["y"] - 0.35, zn],
                              [x1 - 0.5, neon["y"] + neon["tebal"] + 0.35, zn],
                              [x0 + 0.5, neon["y"] + neon["tebal"] + 0.35, zn]], dtype=np.float32)
            self._poly(draw, papan, np.array([12, 13, 18], dtype=np.float32),
                       np.array([0, 0, -1], dtype=np.float32))
            # Strip warna digambar sesudah papan, di bidang yang lebih dekat
            # ke kamera; kalau urutannya dibalik, papan menutup neonnya.
            sx, sy, fwd = self.cam.project(np.array([[x0 + 0.6, neon["y"], zn - 0.02],
                                                     [x1 - 0.6, neon["y"] + neon["tebal"], zn - 0.02]],
                                                    dtype=np.float32))
            if np.all(fwd > 0.8):
                warna = tuple(int(c) for c in neon["warna"])
                draw.polygon([(sx[0], sy[0]), (sx[1], sy[0]), (sx[1], sy[1]), (sx[0], sy[1])],
                             fill=warna)

    def _draw_neon_spill(self, pil: Image.Image, mobil: list) -> None:
        """Tanda neon memantul di aspal: bercak warna, bukan cahaya putih."""
        overlay = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for b in self.buildings:
            neon = b.get("neon")
            z = 14.0 + ((b["z"] - 14.0 - self._travel) % 286.0)
            if not neon or z < 6 or z > 120:
                continue
            sx, sy, fwd = self.cam.project(np.array([[b["x"] * 0.72, 0.02, z]], dtype=np.float32))
            if fwd[0] <= 1.2:
                continue
            r = float(self.cam.f * 3.4 / fwd[0])
            if r < 4:
                continue
            w, h = int(r * 2.2), max(3, int(r * 0.8))
            sprite = self.neon_pool.resize((max(3, w), h), Image.BILINEAR)
            sprite.putalpha(sprite.getchannel("A").point(
                lambda v, k=math.exp(-z / 90.0): int(v * k * 0.55)))
            sprite = Image.merge("RGBA", (
                Image.new("L", sprite.size, int(neon["warna"][0])),
                Image.new("L", sprite.size, int(neon["warna"][1])),
                Image.new("L", sprite.size, int(neon["warna"][2])),
                sprite.getchannel("A")))
            overlay.alpha_composite(sprite, (int(sx[0] - w / 2), int(sy[0] - h / 2)))
        pil.alpha_composite(overlay)

    def _draw_guardrail(self, draw, travel: float) -> None:
        """Pagar pembatas di tepi trotoar: tiang tiap 4 m + palang menyala."""
        for side in (-1, 1):
            gx = side * (ROAD_HALF + 0.55)
            for k in range(0, 40):
                z = 8.0 + k * 4.0 - (travel % 4.0)
                if z > 130:
                    break
                # Palang yang terlalu dekat kamera berubah jadi dinding raksasa:
                # lewati saja, mata tidak akan menyadarinya.
                if z < 6.5:
                    continue
                y0, y1 = 0.42, 0.74
                # Palang: muka menghadap kamera, sedikit memantulkan lampu.
                self._poly(draw, np.array([[gx, y0, z], [gx, y0, z + 4.0],
                                           [gx, y1, z + 4.0], [gx, y1, z]], dtype=np.float32),
                           np.array([96, 98, 96], dtype=np.float32),
                           np.array([-side, 0, 0], dtype=np.float32))
                sx, sy, fwd = self.cam.project(np.array([[gx, 0.0, z], [gx, 0.86, z]], dtype=np.float32))
                if np.all(fwd > 0.8):
                    draw.line([(sx[0], sy[0]), (sx[1], sy[1])], fill=(74, 76, 86),
                              width=max(1, int(self.cam.f * 0.10 / fwd[0])))

    def _skyline_reflection(self, pil: Image.Image) -> None:
        """Lampu kota dipantulkan aspal basah: cermin langit-langit kota."""
        hz = int(self.horizon)
        if hz < 40 or hz > self.H - 120:
            return
        band = pil.crop((0, max(0, hz - 110), self.W, hz))
        band = band.transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(2.2))
        tinggi = min(self.H - hz, int(band.height * 0.62))
        band = band.resize((self.W, tinggi), Image.BILINEAR).convert("RGBA")
        alfa = np.linspace(46, 0, tinggi, dtype=np.float32)[:, None] * np.ones((1, self.W), dtype=np.float32)
        band.putalpha(Image.fromarray(alfa.astype(np.uint8), "L"))
        pil.alpha_composite(band, (0, hz))

    # ---------------- jalan ----------------
    def _draw_road(self, frame: np.ndarray, travel: float, hero_x: float) -> None:
        H, W = self.H, self.W
        top = int(np.ceil(self.horizon)) + 1
        rows = np.arange(top, H, dtype=np.float32)
        dz = self.cam.ground_distance(rows)
        cp, sp = math.cos(self.cam.pitch), math.sin(self.cam.pitch)
        fwd = self.cam.height * sp + dz * cp
        fog = 1.0 - np.exp(-dz / 130.0)

        asphalt = np.array([23, 23, 29], dtype=np.float32)
        shade = np.clip(1.05 - dz / 120.0, 0.72, 1.0)[:, None]
        color = asphalt[None, :] * shade
        color = color * (1 - fog[:, None]) + FOG[None, :] * fog[:, None]
        frame[top:H] = color[:, None, :]
        frame[top:H] += self.road_noise[top:H] * 0.9

        # Lampu depan hero menerangi aspal di depannya. Dihitung untuk seluruh
        # lebar baris: kalau dipotong pada x0..x1, tepi sorot jadi garis keras.
        depan = (dz > 2.5) & (dz < 55)
        if depan.any():
            kolom = np.arange(W, dtype=np.float32)[None, :]
            xc = (self.cam.cx + self.cam.f * (hero_x - self.cam.x) / fwd[depan])[:, None]
            h_w = np.maximum(1.0, self.cam.f * 3.8 / fwd[depan])[:, None]
            it = (205.0 * np.exp(-dz[depan] / 24.0))[:, None]
            fall = np.exp(-(((kolom - xc) / h_w) ** 2) * 1.05) * it
            warna = np.array([1.0, 0.92, 0.72], dtype=np.float32)
            frame[rows[depan].astype(int)] += fall[:, :, None] * warna[None, None, :]

        # Trotoar: di luar badan jalan warnanya beda, jadi jalan punya tepi.
        tepi_kiri = self.cam.cx + self.cam.f * (-ROAD_HALF - self.cam.x) / fwd
        tepi_kanan = self.cam.cx + self.cam.f * (ROAD_HALF - self.cam.x) / fwd
        trotoar = np.array([27, 27, 33], dtype=np.float32)
        for row, xl, xr in zip(rows.astype(int), tepi_kiri, tepi_kanan):
            if xl > 0:
                frame[row, :min(W, int(xl))] = trotoar
            if xr < W:
                frame[row, max(0, int(xr)):] = trotoar

        # Marka: diproyeksikan per baris supaya mengecil ke horizon.
        # Marka pemisah lane ada di ANTARA lane, bukan di tengah lane.
        for gx, putus in ((-LANE_W / 2, True), (LANE_W / 2, True),
                          (-ROAD_HALF, False), (ROAD_HALF, False)):
            sx = self.cam.cx + self.cam.f * (gx - self.cam.x) / fwd
            lebar = np.clip(self.cam.f * 0.14 / fwd, 1.0, 9.0)
            nyala = (((dz + travel) % DASH_PERIOD) < DASH_LEN) if putus else np.ones_like(dz, dtype=bool)
            for row, x, w, on in zip(rows.astype(int), sx, lebar, nyala):
                if not on:
                    continue
                x0, x1 = int(x - w / 2), int(x + w / 2) + 1
                # Tanpa penjagaan ini, indeks negatif memotong seluruh baris
                # dan meninggalkan garis putih selebar layar.
                if x1 <= 0 or x0 >= W:
                    continue
                frame[row, max(0, x0):min(W, x1)] = np.array([226, 224, 198], dtype=np.float32)

    def _draw_lamp_pools(self, pil: Image.Image, travel: float) -> None:
        overlay = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        for lx, lz in self.lamps:
            for k in range(-1, 9):
                zz = lz - (travel % 34.0) + k * 34.0
                if zz < 3 or zz > 190:
                    continue
                sx, sy, fwd = self.cam.project(np.array([[lx, 0.02, zz]], dtype=np.float32))
                if fwd[0] <= 1:
                    continue
                r = float(self.cam.f * 2.2 / fwd[0])
                a = math.exp(-zz / 110.0)
                if a <= 0.05 or r < 3:
                    continue
                w, h = int(r * 2), max(2, int(r * 0.7))
                sprite = self.pool.resize((max(2, w), h), Image.BILINEAR)
                sprite.putalpha(sprite.getchannel("A").point(lambda v, k=a: int(v * k)))
                overlay.alpha_composite(sprite, (int(sx[0] - w / 2), int(sy[0] - h / 2)))
        pil.alpha_composite(overlay)

    # ---------------- kendaraan ----------------
    def _draw_car(self, draw, cx: float, z: float, base: np.ndarray, hero: bool = False,
                  brake: bool = False, wheel_angle: float = 0.0) -> None:
        quads = mesh.car_quads(cx, z, hero=hero, brake=brake, wheel_angle=wheel_angle)
        cam = np.array([self.cam.x, self.cam.height, self.cam.z], dtype=np.float32)
        berurutan = []
        for corners, tag in quads:
            center = corners.mean(axis=0)
            berurutan.append((float(np.linalg.norm(center - cam)), corners, tag, center))
        berurutan.sort(key=lambda item: -item[0])

        for dist, corners, tag, _center in berurutan:
            if tag == mesh.PAINT:
                col = base * 0.92
            elif tag == mesh.GLASS:
                col = np.array([20, 27, 40], dtype=np.float32)
            elif tag == mesh.TRIM:
                col = base * 0.55
            elif tag == mesh.TYRE:
                col = np.array([16, 16, 20], dtype=np.float32)
            elif tag == mesh.PLATE:
                col = np.array([206, 206, 196], dtype=np.float32)
            elif tag == mesh.SHADE:
                col = np.array([8, 8, 12], dtype=np.float32)
            elif tag == mesh.BUMPER:
                col = np.array([26, 26, 32], dtype=np.float32)
            elif tag == mesh.RIM:
                col = np.array([108, 112, 122], dtype=np.float32)
            elif tag == mesh.HEAD:
                col = np.array([236, 246, 255], dtype=np.float32)
            elif tag == "lampu_depan_redup":
                col = np.array([150, 168, 186], dtype=np.float32)
            elif tag == "lampu_rem":
                col = np.array([255, 88, 70], dtype=np.float32)
            elif tag == "lampu_redup":
                col = np.array([186, 40, 34], dtype=np.float32)
            else:
                col = np.array([236, 44, 38], dtype=np.float32)

            if tag in (mesh.PAINT, mesh.TRIM):
                # Muka bodi ikut arah cahaya; kaca dan lampu tidak.
                n = np.cross(corners[1] - corners[0], corners[2] - corners[0])
                norm = float(np.linalg.norm(n)) or 1.0
                tinggi = float(corners[:, 1].mean())
                col = _shade(_fog_mix(col, dist), n / norm) * (0.62 + 0.42 * min(1.0, tinggi / 1.05))
            elif tag == mesh.GLASS:
                col = _fog_mix(col, dist)
            self._draw_quad(draw, corners, col)

    def _draw_quad(self, draw, corners: np.ndarray, color) -> None:
        sx, sy, fwd = self.cam.project(corners)
        if np.any(fwd <= 0.30):
            return
        if sx.max() < -40 or sx.min() > self.W + 40 or sy.max() < -40 or sy.min() > self.H + 40:
            return
        draw.polygon(list(zip(sx.tolist(), sy.tolist())),
                     fill=tuple(int(min(255, max(0, c))) for c in color))

    # ---------------- bayangan & pantulan aspal ----------------
    def _shadow(self, overlay: Image.Image, cx: float, z: float, panjang: float = 2.3) -> None:
        """Bayangan lembut di bawah mobil: dua elips, bukan satu kotak gelap."""
        d = ImageDraw.Draw(overlay)
        for scale, alpha in ((1.0, 96), (1.16, 32)):
            pts = []
            for k in range(16):
                a = 2 * math.pi * k / 16
                pts.append([cx + math.cos(a) * 0.95 * scale, 0.01, z + math.sin(a) * panjang * scale])
            sx, sy, fwd = self.cam.project(np.array(pts, dtype=np.float32))
            if np.any(fwd <= 0.5):
                continue
            d.polygon(list(zip(sx.tolist(), sy.tolist())), fill=(0, 0, 0, alpha))

    def _reflection(self, overlay: Image.Image, cx: float, z: float, base: np.ndarray,
                    hero: bool = False) -> None:
        """Pantulan di aspal basah: hanya lampu, bukan seluruh bodi.

        Mencerminkan seluruh bodi pernah membuat balok abu-abu besar menutupi
        jalan di depan kamera. Yang benar-benar terlihat di aspal malam hari
        adalah garis lampu yang memanjang ke arah kamera.
        """
        if z > 90:
            return
        d = ImageDraw.Draw(overlay)
        for corners, tag in mesh.car_quads(cx, z, hero=hero, brake=False):
            if tag in (mesh.BRAKE, "lampu_rem"):
                warna = np.array([225, 46, 40], dtype=np.float32)
            elif tag == mesh.LIGHT:
                warna = np.array([205, 40, 36], dtype=np.float32)
            elif tag == mesh.HEAD:
                warna = np.array([235, 238, 225], dtype=np.float32)
            elif tag == mesh.PLATE:
                warna = np.array([150, 150, 145], dtype=np.float32)
            else:
                continue
            for lipat, alfa in ((0.62, 34.0), (0.40, 20.0), (0.24, 10.0)):
                pts = corners.copy()
                pts[:, 1] = -pts[:, 1] * lipat
                pts[:, 2] = pts[:, 2] - 0.30
                sx, sy, fwd = self.cam.project(pts)
                if np.any(fwd <= 0.6):
                    continue
                if sy.max() - sy.min() > self.H * 0.35:
                    continue
                col = tuple(int(min(255, max(0, c))) for c in warna) + (int(alfa),)
                d.polygon(list(zip(sx.tolist(), sy.tolist())), fill=col)

    def _draw_windows(self, draw, b: dict) -> None:
        zc = b["z"] - b["d"] / 2 - 0.02
        cols = max(1, int(b["w"] / 1.5))
        rows = max(1, int((b["h"] - 3.0) / 2.4))
        step_x = b["w"] / cols
        rng = np.random.default_rng(int(abs(b["x"]) * 13 + b["z"] * 7))
        for r in range(rows):
            y0 = 2.0 + r * 2.4
            if y0 + 1.2 > b["h"]:
                break
            for c in range(cols):
                x0 = b["x"] - b["w"] / 2 + 0.5 + c * step_x
                if rng.random() > 0.72:
                    continue
                col = (np.array([255, 222, 158], dtype=np.float32) if rng.random() < 0.78
                       else np.array([176, 212, 255], dtype=np.float32))
                self._poly(draw, np.array([[x0, y0, zc], [x0 + step_x * 0.62, y0, zc],
                                           [x0 + step_x * 0.62, y0 + 1.25, zc], [x0, y0 + 1.25, zc]],
                                          dtype=np.float32),
                           col, np.array([0, 0, -1], dtype=np.float32))

    def _draw_lamp(self, draw, lx: float, lz: float) -> None:
        sx, sy, fwd = self.cam.project(np.array([[lx, 0, lz], [lx, 7.2, lz]], dtype=np.float32))
        if np.any(fwd <= 0.6):
            return
        draw.line([(sx[0], sy[0]), (sx[1], sy[1])], fill=(58, 62, 78), width=max(1, int(self.cam.f * 0.12 / fwd[0])))
        r = max(1, int(self.cam.f * 0.22 / fwd[0]))
        draw.ellipse([sx[1] - r, sy[1] - r, sx[1] + r, sy[1] + r], fill=(255, 226, 170))

    # ---------------- frame ----------------
    def render_frame(self, index: int) -> np.ndarray:
        t = index / self.fps
        if self._timeline is None:
            self._timeline = traffic.timeline(self.dur, self.fps)
        self._state = self._timeline[min(len(self._timeline) - 1, max(0, index))]
        lane = self._state.hero_lane
        hero_x = (lane - 1) * LANE_W
        # Kamera mengikuti perpindahan lane dengan jeda, seperti kamera mobil.
        self.cam.x += (hero_x - self.cam.x) * 0.14
        self.cam.height = 1.75 + 0.012 * math.sin(t * 7.3)
        travel = self._state.travel

        frame = self.sky.copy()
        for sx, sy, ph, amp in self.stars:
            v = 105 + 130 * (0.5 + 0.5 * math.sin(t * 2.7 + ph)) * amp
            frame[sy, sx] = (v, v, min(255.0, v + 22))

        self._draw_road(frame, travel, hero_x)

        pil = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
        draw = ImageDraw.Draw(pil)

        # Bangunan diam di dunia; kamera yang maju, jadi z-nya berkurang dan
        # yang sudah lewat dipakai ulang di kejauhan (perioda 286 m).
        for b in self.buildings:
            z = 14.0 + ((b["z"] - 14.0 - travel) % 286.0)
            if z < 4 or z > 280:
                continue
            self._draw_box(draw, b["x"] - b["w"] / 2, b["x"] + b["w"] / 2, 0.0, b["h"],
                           z - b["d"] / 2, z + b["d"] / 2, b["base"])
            if z < 150 and b["h"] > 8:
                self._draw_windows(draw, {**b, "z": z})
            if z < 120:
                self._draw_building_extras(draw, b, z)

        # Aspal basah memantulkan lampu kota sebelum mobil menutupinya.
        self._travel = travel
        self._skyline_reflection(pil)
        self._draw_neon_spill(pil, [])
        draw = ImageDraw.Draw(pil)
        self._draw_guardrail(draw, travel)

        self._draw_lamp_pools(pil, travel)
        draw = ImageDraw.Draw(pil)
        for lamp_x, lamp_z in self.lamps:
            for k in range(-1, 9):
                zz = lamp_z - (travel % 34.0) + k * 34.0
                if 3 < zz < 190:
                    self._draw_lamp(draw, lamp_x, zz)

        mobil = self._state.cars

        # Bayangan dulu (di bawah mobil), lalu mobil, lalu pantulan di aspal.
        bawah = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        for car in mobil:
            if car.z > traffic.Z_BELAKANG:
                self._shadow(bawah, car.x, car.z)
        self._shadow(bawah, hero_x, 0.0, panjang=2.5)
        pil.alpha_composite(bawah)
        draw = ImageDraw.Draw(pil)

        for car in mobil:
            if car.z <= traffic.Z_BELAKANG:
                continue
            self._draw_car(draw, car.x, car.z, self.other_colors[car.variant % len(self.other_colors)],
                           wheel_angle=travel / mesh.WHEEL_R)

        # Lampu rem menyala kalau ada mobil lambat tepat di depan lane hero.
        rem = any(abs(car.x - hero_x) < 1.4 and 3.0 < car.z < 24.0 for car in mobil
                  if car.z > 0)
        self._draw_car(draw, hero_x, 0.0, self.hero_color, hero=True, brake=rem,
                       wheel_angle=travel / mesh.WHEEL_R)

        # Aspal basah: pantulan tiap mobil, dopet makin ke bawah.
        pantul = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        for car in mobil:
            if car.z > traffic.Z_BELAKANG:
                self._reflection(pantul, car.x, car.z, self.other_colors[car.variant % len(self.other_colors)])
        self._reflection(pantul, hero_x, 0.0, self.hero_color, hero=True)
        pil.alpha_composite(pantul)

        if self.vfx_on:
            vfx.semburan(pil, self.cam, hero_x, index, self.fps, brake=rem,
                         kecepatan=float(self.travel[index]))

        frame = self._motion_blur(pil)
        self._bloom(frame)
        if self.vfx_on:
            frame = vfx.kilau(frame, self.cam, t, self.dur, biji=index)
        frame = postfx.grade(frame, kontras=1.18, saturasi=1.18, angkat=1.5)

        # Teks di layar digambar setelah grade supaya tetap tajam.
        teks = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
        caption.draw(teks, t, self.dur, root=self.root)
        frame = np.asarray(teks.convert("RGB"), dtype=np.float32)

        postfx.grain(frame, self.rng, 2.6)
        frame *= self.vignette[:, :, None]
        postfx.fade_to_black(frame, t, self.dur)
        return np.clip(frame, 0, 255).astype(np.uint8)

    def _motion_blur(self, pil: Image.Image) -> np.ndarray:
        """Zoom blur radial dari titik hilang: kesan kamera melaju, bukan gambar diam."""
        img = pil.convert("RGB")
        k = 1.035
        cx, hy = self.cam.cx, self.horizon
        zoom = img.transform(img.size, Image.AFFINE,
                             (k, 0, cx * (1 - k), 0, k, hy * (1 - k)), Image.BILINEAR)
        base = np.asarray(img, dtype=np.float32)
        kabur = np.asarray(zoom, dtype=np.float32)
        rows = np.arange(self.H, dtype=np.float32)[:, None, None]
        bobot = np.clip((rows - hy) / max(1.0, self.H - hy), 0.0, 1.0) * 0.42
        return base * (1 - bobot) + kabur * bobot

    def _bloom(self, frame: np.ndarray) -> None:
        small = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).resize(
            (self.W // 4, self.H // 4), Image.BILINEAR)
        arr = np.asarray(small, dtype=np.float32)
        luma = arr.max(axis=2)
        mask = np.clip((luma - 150) / 60.0, 0.0, 1.0)[:, :, None]
        glow = Image.fromarray(np.clip(arr * mask, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
        frame += np.asarray(glow.resize((self.W, self.H), Image.BILINEAR), dtype=np.float32) * 0.72
