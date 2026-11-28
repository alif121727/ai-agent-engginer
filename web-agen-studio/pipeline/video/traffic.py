"""Lalu lintas: kecepatan nyata (m/detik), hero boleh mengerem.

Versi lama memakai jadwal tempel: mobil latar bisa berada tepat di lajur yang
dimasuki hero, jadi hero terlihat menabrak saat menyalip. Sekarang:

1. Tiap mobil punya kecepatan sendiri; posisi relatif terhadap hero adalah
   hasil integral (v_mobil - v_hero), bukan rumus tempel.
2. Hero menyalip hanya kalau lajur sebelah kosong pada rentang `CLEAR_BACK`
   sampai `CLEAR_FRONT`. Kalau tidak ada celah, hero **mengerem** mengikuti
   mobil di depannya — sama seperti pengemudi sungguhan.
3. Setelah menyalip, hero kembali ke lajur semula kalau mobil yang disalip
   sudah di belakang dan lajur asal kosong.
4. Tidak ada teleport: satu-satunya jaring pengaman adalah jarak minimum
   `MIN_GAP` yang dijamin oleh aturan mengerem di atas.

Setelah `SOLO_FROM` (detik 23) mobil yang tersisa dipercepat menjauh lalu
dilepas di balik kabut, jadi hero benar-benar sendirian.
"""
import math
from dataclasses import dataclass, field

LANE_W = 3.6
HERO_LANE = 1
SOLO_FROM = 0.7667          # detik 23 dari 30: hero melaju sendirian

CAR_LEN = 4.52
MIN_GAP = 6.0               # jarak bersih minimum antar mobil selajur
CLEAR_BACK = 14.0           # lajur tujuan harus kosong sejauh ini di belakang
CLEAR_FRONT = 34.0          # ... dan sejauh ini di depan
MERGE_TIME = 0.9            # detik untuk berpindah lajur
Z_FAR = 240.0
# Mobil yang sudah lewat lebih dari ini dibuang dari simulasi. Batasnya
# bukan belaka soal performa: kamera ada 10,5 m di belakang hero, jadi mobil
# di z = -7 tampil setinggi layar penuh dan menutupi seluruh gambar.
Z_BELAKANG = -3.0

V_HERO = 20.0               # m/detik (72 km/jam)
V_HERO_SOLO = 26.0
ACCEL, BRAKE = 4.0, 6.0     # m/detik^2

# (detik muncul, lane, kecepatan mobil m/detik). Hero 20 m/detik, jadi mobil
# di bawah 20 akan disalip; di atas 20 menjauh sendiri.
SPAWN = [
    (0.2, 1, 13.0), (0.8, 0, 21.0), (3.4, 2, 18.5), (5.6, 1, 12.0),
    (8.8, 0, 19.0), (10.4, 1, 11.5), (12.6, 2, 21.0), (14.6, 1, 12.0),
    (17.4, 2, 18.5), (19.4, 0, 20.0),
]
SPAWN_Z = 62.0


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


@dataclass
class Car:
    lane: int
    x: float
    z: float
    speed: float = 0.0
    variant: int = 0
    being_passed: bool = False


@dataclass
class State:
    t: float
    hero_lane: float
    cars: list = field(default_factory=list)
    hero_speed: float = V_HERO
    travel: float = 0.0


def _lane_clear(cars: list, lane: int, back: float = CLEAR_BACK,
                front: float = CLEAR_FRONT, menjauh_dari: float = None) -> bool:
    """Kosongkah `lane` pada rentang z [-back, +front]?

    `menjauh_dari` = kecepatan hero: mobil di depan yang lebih cepat darinya
    tidak dihitung sebagai penghalang, karena jaraknya membesar sendiri.
    """
    for c in cars:
        if c.lane != lane:
            continue
        if not (-back - CAR_LEN <= c.z <= front + CAR_LEN):
            continue
        if menjauh_dari is not None and c.z > 0 and c.speed > menjauh_dari + 0.8:
            continue
        return False
    return True


_lewat: dict = {}


def simulate(dur: float, fps: int) -> list:
    dt = 1.0 / fps
    global kunsi_cache
    frames = int(round(dur * fps))
    solo_t = SOLO_FROM * dur

    cars: list = []
    spawned: set = set()
    hero_lane = float(HERO_LANE)
    target_lane = float(HERO_LANE)
    merge_from = float(HERO_LANE)
    merging = 0.0
    overtaking: Car = None
    jeda = 0.0             # detik tenang setelah kembali ke lajur semula
    pulang = False         # transisi yang sedang berjalan adalah kembali ke lajur 1
    v = V_HERO
    travel = 0.0
    out: list = []
    lewat: list = []          # (detik, lane) saat sebuah mobil melewati hero

    for i in range(frames):
        t = i * dt
        solo = t >= solo_t

        if not solo:
            for idx, (ts, lane, vc) in enumerate(SPAWN):
                if idx in spawned or t < ts:
                    continue
                if any(c.lane == lane and c.z > SPAWN_Z - 40.0 for c in cars):
                    continue
                spawned.add(idx)
                cars.append(Car(lane=lane, x=(lane - 1) * LANE_W, z=SPAWN_Z,
                                speed=vc, variant=(lane + idx) % 3))

        # --- keputusan hero -------------------------------------------------
        hero_x = (hero_lane - 1) * LANE_W
        depan = [c for c in cars if abs(c.x - hero_x) < LANE_W * 0.55 and c.z > 0]
        terdekat = min(depan, key=lambda c: c.z) if depan else None

        if jeda > 0:
            jeda -= dt

        if merging > 0:
            merging -= dt
            k = smoothstep(1.0 - max(0.0, merging) / MERGE_TIME)
            hero_lane = merge_from + (target_lane - merge_from) * k
            if merging <= 0:
                hero_lane = target_lane
                if pulang:
                    jeda = 1.0
                    pulang = False
        else:
            hero_lane = target_lane
            if overtaking is not None and overtaking.z <= Z_BELAKANG:
                overtaking = None
            # 1) kembali ke lajur semula kalau sudah lewat
            if target_lane != HERO_LANE and (solo or overtaking is None) \
                    and _lane_clear(cars, HERO_LANE, back=9.0, front=12.0, menjauh_dari=v):
                merge_from, target_lane = target_lane, float(HERO_LANE)
                merging = MERGE_TIME
                pulang = True
            # 2) baru cari salipan berikutnya
            if merging <= 0 and jeda <= 0 and overtaking is None and not solo \
                    and terdekat is not None and 12.0 < terdekat.z < 26.0 \
                    and terdekat.speed < V_HERO - 1.5 and t < solo_t - 1.2:
                # Lajur tengah boleh jadi tujuan: kadang cukup pindah ke sana
                # untuk melewati mobil lambat, lalu kembali ke lajur semula.
                for lane in sorted((0, 1, 2), key=lambda l: (abs(l - 1), l)):
                    if abs(lane - target_lane) != 1:
                        continue
                    if _lane_clear(cars, lane, menjauh_dari=v):
                        merge_from, target_lane = target_lane, float(lane)
                        merging = MERGE_TIME
                        overtaking = terdekat
                        break

        # --- kecepatan hero -------------------------------------------------
        v_maks = V_HERO_SOLO if solo else V_HERO
        hero_x = (hero_lane - 1) * LANE_W
        depan = [c for c in cars if abs(c.x - hero_x) < LANE_W * 0.55 and c.z > 0]
        terdekat = min(depan, key=lambda c: c.z) if depan else None
        if terdekat is not None and terdekat.z < CAR_LEN + MIN_GAP + 8.0:
            v_target = min(v_maks, terdekat.speed)
        else:
            v_target = v_maks
        if v < v_target:
            v = min(v_target, v + ACCEL * dt)
        else:
            v = max(v_target, v - BRAKE * dt)

        # --- integrasi ------------------------------------------------------
        for c in cars:
            c.speed += (3.0 * dt) if (solo or t > solo_t - 1.2) else 0.0
            sebelum = c.z
            c.z += (c.speed - v) * dt
            if sebelum > 0 >= c.z:
                lewat.append((round(t, 2), c.lane))
        travel += v * dt
        cars = [c for c in cars if Z_BELAKANG < c.z < Z_FAR]
        if t >= solo_t + 0.5:
            cars = []

        out.append(State(t=t, hero_lane=hero_lane,
                         cars=[Car(c.lane, c.x, c.z, c.speed, c.variant, c is overtaking)
                               for c in cars],
                         hero_speed=v, travel=travel))
    _lewat[(round(dur, 3), fps)] = lewat
    return out


def lewat(dur: float, fps: int = 30) -> list:
    """Detik saat tiap mobil melewati hero — dipakai untuk efek suara whoosh."""
    timeline(dur, fps)
    return _lewat.get((round(dur, 3), fps), [])


_cache: dict = {}


def timeline(dur: float, fps: int) -> list:
    kunci = (round(dur, 3), fps)
    if kunci not in _cache:
        _cache[kunci] = simulate(dur, fps)
    return _cache[kunci]


def _frame(t: float, dur: float, fps: int) -> State:
    tl = timeline(dur, fps)
    return tl[min(len(tl) - 1, max(0, int(round(t * fps))))]


def hero_lane(t: float, dur: float, fps: int = 30) -> float:
    return _frame(t, dur, fps).hero_lane


def traffic_at(t: float, dur: float, width: float = 0, fps: int = 30) -> list:
    return _frame(t, dur, fps).cars


def events(dur: float, fps: int = 30) -> list:
    """Daftar manuver lajur: (mulai, selesai, lane tujuan)."""
    hasil, aktif = [], None
    for st in timeline(dur, fps):
        if aktif is None and abs(st.hero_lane - HERO_LANE) > 0.01:
            aktif = [st.t, st.t, st.hero_lane]
        elif aktif is not None:
            aktif[1] = st.t
            if abs(st.hero_lane - HERO_LANE) < 0.01:
                hasil.append((aktif[0], aktif[1], round(aktif[2])))
                aktif = None
    if aktif is not None:
        hasil.append((aktif[0], aktif[1], round(aktif[2])))
    return hasil
