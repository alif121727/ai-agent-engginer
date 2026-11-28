"""Mesh mobil: bodi hasil loft spline, roda silinder berjari yang berputar.

Koordinat lokal: X kanan, Y atas, Z maju. Panjang 4,52 m, lebar 1,86 m,
tinggi atap 1,33 m. Tiap muka adalah poligon ber-tag warna; pemanggil
mengurutkan jauh-ke-dekat sebelum menggambar.

Bentuk dibangun dari kurva, bukan daftar kotak:
- `_top(z)`   : garis atap/hood sepanjang mobil (spline Catmull-Rom)
- `_half(y,z)`: setengah lebar bodi pada ketinggian tertentu, dengan tonjolan
                fender di atas roda dan penyempitan di moncong/buritan
- roda        : silinder 14 sisi + pelek + 5 jari yang ikut jarak tempuh

LOD: `z > 55` memakai 9 stasiun tanpa jari roda, `z > 130` siluet 5 stasiun.
"""
import math

import numpy as np

PAINT, GLASS, TRIM, LIGHT, PLATE, TYRE = "cat", "kaca", "trim", "lampu", "plat", "ban"
RIM, HEAD, BRAKE = "pelek", "lampu_depan", "lampu_rem"
SHADE, BUMPER = "naungan", "bumper"

REAR, FRONT = -2.26, 2.26
BELT = 0.88           # garis pinggang: di sini bodi berhenti dan kaca mulai
ROOF = 1.36
SILL = 0.30           # ambang bawah bodi; roda menonjol di bawahnya
HALF = 0.92
ARCH_Z = (-1.35, 1.30)
WHEEL_R = 0.34
WHEEL_W = 0.24

# Garis luar bodi (kap, dek) di luar kabin. Di dalam kabin, atap & kaca
# datang dari greenhouse, jadi nilai di sini diabaikan.
_TOP = [(-2.26, 0.90), (-2.05, 0.96), (-1.60, 0.97), (-1.35, 0.94),
        (-1.00, 0.92), (0.30, 0.90), (0.55, 0.90), (0.90, 0.86),
        (1.30, 0.82), (1.80, 0.74), (2.15, 0.66), (2.26, 0.60)]
CABIN = (-1.35, 0.55)  # rentang z kabin (kaca belakang .. kaca depan)
_WIDTH = [(SILL, 0.78), (0.40, 0.86), (0.56, 0.91), (0.72, 0.925), (BELT, 0.90)]

# Kabin: kaca depan, atap, kaca belakang (fastback).
WS_BASE, WS_TOP = 0.55, 0.10     # z dasar & puncak kaca depan
RW_TOP, RW_BASE = -0.75, -1.35   # puncak & dasar kaca belakang
GREEN_W_ROOF = 0.62


def _catmull(points, samples: int):
    p = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        for s in range(samples):
            t = s / samples
            t2, t3 = t * t, t * t * t
            def h(a, b, c, d):
                return 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2
                              + (-a + 3 * b - 3 * c + d) * t3)
            out.append((h(p0[0], p1[0], p2[0], p3[0]), h(p0[1], p1[1], p2[1], p3[1])))
    out.append(points[-1])
    return out


_TOP_CURVE = _catmull(_TOP, 4)


def _top(z: float) -> float:
    return float(np.interp(z, [p[0] for p in _TOP_CURVE], [p[1] for p in _TOP_CURVE]))


def _deck(z: float) -> float:
    """Batas atas bodi: garis pinggang di dalam kabin, garis luar di luarnya."""
    if CABIN[0] <= z <= CABIN[1]:
        return BELT
    return _top(z)


def _half(y: float, z: float) -> float:
    w = float(np.interp(y, [p[0] for p in _WIDTH], [p[1] for p in _WIDTH])) * (HALF / 0.93)
    for za in ARCH_Z:
        w += 0.030 * math.exp(-((z - za) / 0.70) ** 2)
    if abs(z) > 1.86:
        w *= 1.0 - 0.10 * (abs(z) - 1.86) / 0.40
    return w


def _poly(points, tag: str):
    return np.array(points, dtype=np.float32), tag


def stations(level: int) -> list:
    if level >= 2:
        return [-2.26, -1.2, 0.2, 1.4, 2.26]
    return list(np.linspace(-2.26, 2.26, 9 if level == 1 else 17))


def body_quads(cx: float, z: float, level: int = 0) -> list:
    quads: list = []
    zs = [z + s for s in stations(level)]
    bands = [(SILL, 0.40), (0.40, 0.56), (0.56, 0.72), (0.72, BELT)]

    for side in (1, -1):
        for ya, yb in bands:
            for za, zb in zip(zs, zs[1:]):
                quads.append(_poly([
                    (cx + side * _half(ya, za - z), ya, za),
                    (cx + side * _half(ya, zb - z), ya, zb),
                    (cx + side * _half(yb, zb - z), yb, zb),
                    (cx + side * _half(yb, za - z), yb, za),
                ], PAINT))

    for za, zb in zip(zs, zs[1:]):
        ya, yb = _deck(za - z), _deck(zb - z)
        wa, wb = _half(min(ya, BELT), za - z), _half(min(yb, BELT), zb - z)
        for side in (1, -1):
            quads.append(_poly([
                (cx, ya + 0.02, za), (cx + side * wa, ya, za),
                (cx + side * wb, yb, zb), (cx, yb + 0.02, zb),
            ], PAINT))

    for zz in (z + REAR, z + FRONT):
        ys = (SILL, 0.40, 0.56, 0.72, BELT)
        kiri = [(cx - _half(y, zz - z), y, zz) for y in ys]
        kanan = [(cx + _half(y, zz - z), y, zz) for y in reversed(ys)]
        quads.append(_poly(kiri + [(cx, _deck(zz - z), zz)] + kanan, PAINT))

    quads.append(_poly([(cx - _half(SILL, s), SILL, z + s) for s in stations(level)]
                       + [(cx + _half(SILL, s), SILL, z + s)
                          for s in reversed(stations(level))], TRIM))
    return quads


def greenhouse_quads(cx: float, z: float) -> list:
    """Kabin: kaca depan miring, atap, kaca belakang, dua kaca samping + pilar B."""
    quads = []
    wb = _half(BELT, 0.0) * 0.98
    wr = GREEN_W_ROOF
    zb, zf = z + CABIN[0], z + CABIN[1]
    zt0, zt1 = z + RW_TOP, z + WS_TOP
    yb, yr = BELT, ROOF

    quads.append(_poly([(cx - wr, yr, zt1), (cx + wr, yr, zt1),
                        (cx + wb, yb, zf), (cx - wb, yb, zf)], GLASS))
    quads.append(_poly([(cx - wb, yb, zb), (cx + wb, yb, zb),
                        (cx + wr, yr, zt0), (cx - wr, yr, zt0)], GLASS))
    for side in (1, -1):
        quads.append(_poly([(cx, yr + 0.018, zt0), (cx + side * wr, yr, zt0),
                            (cx + side * wr, yr, zt1), (cx, yr + 0.018, zt1)], PAINT))
        for za, zb2 in ((zb + 0.10, z - 0.14), (z - 0.06, zf - 0.12)):
            t0 = (za - zb) / (zf - zb)
            t1 = (zb2 - zb) / (zf - zb)
            w0 = wb + (wr - wb) * 0.75
            quads.append(_poly([
                (cx + side * (w0 + 0.004), yb + 0.09, za),
                (cx + side * (w0 + 0.004), yb + 0.09, zb2),
                (cx + side * (wr + 0.004), yr - 0.05, zt0 + (zt1 - zt0) * t1),
                (cx + side * (wr + 0.004), yr - 0.05, zt0 + (zt1 - zt0) * t0),
            ], GLASS))
        quads.append(_poly([(cx + side * (wb + 0.010), yb, z - 0.16),
                            (cx + side * (wb + 0.010), yb, z - 0.02),
                            (cx + side * (wr + 0.010), yr, zt1 - 0.02),
                            (cx + side * (wr + 0.010), yr, zt1 - 0.14)], PAINT))
    quads.append(_poly([(cx - wb, yb, zb), (cx + wb, yb, zb),
                        (cx + wb, yb, zf), (cx - wb, yb, zf)], TRIM))
    return quads


def wheel_quads(cx: float, z: float, angle: float = 0.0, level: int = 0) -> list:
    quads = []
    seg = 14 if level == 0 else (8 if level == 1 else 6)
    for side in (-1, 1):
        for wz in ARCH_Z:
            zc = z + wz
            x_out = cx + side * (_half(0.42, wz) - 0.02)
            x_in = x_out - side * WHEEL_W
            ring_out, ring_in = [], []
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg
                y = WHEEL_R + WHEEL_R * math.sin(a)
                dz = WHEEL_R * math.cos(a)
                ring_out.append((x_out, y, zc + dz))
                ring_in.append((x_in, y, zc + dz))
            for k in range(seg):
                quads.append(_poly([ring_out[k], ring_out[k + 1], ring_in[k + 1], ring_in[k]], TYRE))
            x_side = cx + side * (_half(0.60, wz) + 0.002)
            for k in range(12):
                a0 = 2 * math.pi * k / 12
                a1 = 2 * math.pi * (k + 1) / 12
                r0, r1 = WHEEL_R - 0.012, WHEEL_R + 0.05
                quads.append(_poly([
                    (x_side, WHEEL_R + r0 * math.sin(a0), zc + r0 * math.cos(a0)),
                    (x_side, WHEEL_R + r1 * math.sin(a0), zc + r1 * math.cos(a0)),
                    (x_side, WHEEL_R + r1 * math.sin(a1), zc + r1 * math.cos(a1)),
                    (x_side, WHEEL_R + r0 * math.sin(a1), zc + r0 * math.cos(a1)),
                ], SHADE))
            if level == 0:
                disc_x = x_out + side * 0.004
                r_disc = WHEEL_R * 0.62
                for k in range(seg):
                    a0 = 2 * math.pi * k / seg
                    a1 = 2 * math.pi * (k + 1) / seg
                    quads.append(_poly([
                        (disc_x, WHEEL_R + r_disc * math.sin(a0), zc + r_disc * math.cos(a0)),
                        (disc_x, WHEEL_R + r_disc * math.sin(a1), zc + r_disc * math.cos(a1)),
                        (disc_x, WHEEL_R + r_disc * 0.55 * math.sin(a1), zc + r_disc * 0.55 * math.cos(a1)),
                        (disc_x, WHEEL_R + r_disc * 0.55 * math.sin(a0), zc + r_disc * 0.55 * math.cos(a0)),
                    ], RIM))
                for j in range(5):
                    a = angle + 2 * math.pi * j / 5
                    r0, r1, hull = 0.055, r_disc * 0.92, 0.022
                    p0 = (disc_x + side * 0.002, WHEEL_R + r0 * math.sin(a), zc + r0 * math.cos(a))
                    p1 = (disc_x + side * 0.002, WHEEL_R + r1 * math.sin(a), zc + r1 * math.cos(a))
                    quads.append(_poly([
                        (p0[0], p0[1] + hull * math.cos(a), p0[2] - hull * math.sin(a)),
                        (p1[0], p1[1] + hull * 0.45 * math.cos(a), p1[2] - hull * 0.45 * math.sin(a)),
                        (p1[0], p1[1] - hull * 0.45 * math.cos(a), p1[2] + hull * 0.45 * math.sin(a)),
                        (p0[0], p0[1] - hull * math.cos(a), p0[2] + hull * math.sin(a)),
                    ], RIM))
    return quads


def detail_quads(cx: float, z: float, brake: bool = False, hero: bool = False) -> list:
    quads = []
    zr, zf = z + REAR - 0.01, z + FRONT + 0.01
    wr = _half(0.62, REAR)
    wf = _half(0.56, FRONT)

    for s in (-1, 1):
        # Unit luar (lebar) dan unit dalam (sempit), dipisah garis bodi.
        quads.append(_poly([(cx + s * wr * 0.55, 0.70, zr), (cx + s * wr * 0.93, 0.70, zr),
                            (cx + s * wr * 0.93, 0.83, zr), (cx + s * wr * 0.55, 0.83, zr)],
                           BRAKE if brake else LIGHT))
        quads.append(_poly([(cx + s * wr * 0.16, 0.735, zr), (cx + s * wr * 0.48, 0.735, zr),
                            (cx + s * wr * 0.48, 0.795, zr), (cx + s * wr * 0.16, 0.795, zr)],
                           BRAKE if brake else LIGHT))
        quads.append(_poly([(cx + s * wf * 0.36, 0.62, zf), (cx + s * wf * 0.94, 0.60, zf),
                            (cx + s * wf * 0.94, 0.74, zf), (cx + s * wf * 0.36, 0.76, zf)], HEAD))
    quads.append(_poly([(cx - wf * 0.34, 0.30, zf), (cx + wf * 0.34, 0.30, zf),
                        (cx + wf * 0.30, 0.56, zf), (cx - wf * 0.30, 0.56, zf)], TRIM))
    quads.append(_poly([(cx - 0.19, 0.44, zr), (cx + 0.19, 0.44, zr),
                        (cx + 0.19, 0.57, zr), (cx - 0.19, 0.57, zr)], PLATE))
    quads.append(_poly([(cx - wr * 0.98, 0.26, zr), (cx + wr * 0.98, 0.26, zr),
                        (cx + wr * 0.98, 0.42, zr), (cx - wr * 0.98, 0.42, zr)], BUMPER))
    for s in (-1, 1):
        quads.append(_poly([(cx + s * 0.30, 0.32, zr), (cx + s * 0.44, 0.32, zr),
                            (cx + s * 0.44, 0.39, zr), (cx + s * 0.30, 0.39, zr)], TRIM))
    wz = z + 0.86
    for s in (-1, 1):
        x0 = cx + s * _half(BELT, 0.86)
        quads.append(_poly([(x0, 1.06, wz - 0.07), (x0 + s * 0.17, 1.03, wz - 0.05),
                            (x0 + s * 0.17, 1.11, wz - 0.05), (x0, 1.13, wz - 0.07)], TRIM))
    if hero:
        ws = _half(0.95, REAR) * 0.92
        quads.append(_poly([(cx - ws, 1.04, zr + 0.06), (cx + ws, 1.04, zr + 0.06),
                            (cx + ws, 1.09, zr + 0.02), (cx - ws, 1.09, zr + 0.02)], TRIM))
    return quads


def level_for(z: float) -> int:
    if z > 130:
        return 2
    if z > 55:
        return 1
    return 0


def car_quads(cx: float, z: float, hero: bool = False, brake: bool = False,
              wheel_angle: float = 0.0) -> list:
    lvl = 0 if hero else level_for(z)
    quads = wheel_quads(cx, z, angle=wheel_angle, level=lvl)
    quads += body_quads(cx, z, level=lvl)
    if lvl < 2:
        quads += greenhouse_quads(cx, z)
    quads += detail_quads(cx, z, brake=brake, hero=hero)
    if not hero:
        swap = {LIGHT: "lampu_redup", HEAD: "lampu_depan_redup"}
        quads = [(p, swap.get(tag, tag)) for p, tag in quads]
    return quads
