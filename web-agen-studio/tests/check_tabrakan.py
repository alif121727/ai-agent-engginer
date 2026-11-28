"""Gerbang tabrakan: tidak boleh ada dua mobil yang saling menembus.

Diukur dari simulasi yang sama yang dipakai merender (bukan dari piksel),
karena kecelakaan yang terlihat di video berasal dari data posisi:
dua mobil dengan irisan lateral > 1,9 m harus berjarak memanjang minimal
`CAR_LEN + MIN_GAP`. Termasuk hero (selalu di z=0, x = lane hero).
"""
import json
import os
import sys

sys.path.insert(0, ".")

from pipeline.video import traffic  # noqa: E402

LATERAL = 1.9
DUR = float(os.environ.get("DUR", "30"))


def main() -> None:
    fps = 30
    tl = traffic.timeline(DUR, fps)
    pelanggaran = []
    jarak_min = 1e9
    for st in tl:
        hero_x = (st.hero_lane - 1) * traffic.LANE_W
        semua = [("hero", hero_x, 0.0)] + [(f"m{i}", c.x, c.z) for i, c in enumerate(st.cars)]
        for i in range(len(semua)):
            for j in range(i + 1, len(semua)):
                a, b = semua[i], semua[j]
                if abs(a[1] - b[1]) >= LATERAL:
                    continue
                jarak = abs(a[2] - b[2])
                jarak_min = min(jarak_min, jarak)
                if jarak < traffic.CAR_LEN + traffic.MIN_GAP - 0.01:
                    pelanggaran.append({"t": round(st.t, 2), "a": a[0], "b": b[0],
                                        "dz": round(jarak, 2), "x_a": round(a[1], 2),
                                        "x_b": round(b[1], 2)})

    manuver = traffic.events(DUR, fps)
    hasil = {
        "durasi": DUR,
        "frame": len(tl),
        "manuver_lajur": len(manuver),
        "jarak_min_saat_sejalur": round(jarak_min, 2) if jarak_min < 1e8 else None,
        "pelanggaran": len(pelanggaran),
        "contoh": pelanggaran[:5],
        "lulus": not pelanggaran and len(manuver) >= 3,
    }
    os.makedirs("logs", exist_ok=True)
    with open("logs/tabrakan-check.json", "w", encoding="utf-8") as f:
        json.dump(hasil, f, ensure_ascii=False, indent=2)
    print(json.dumps(hasil, ensure_ascii=False, indent=2))
    sys.exit(0 if hasil["lulus"] else 1)


if __name__ == "__main__":
    main()
