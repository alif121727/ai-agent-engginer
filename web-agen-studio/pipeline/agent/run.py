"""Jalankan rencana langkah demi langkah, dengan gerbang dan catatan keputusan.

Bedanya dengan skrip biasa: kalau sebuah gerbang gagal, langkah berikutnya
TIDAK dijalankan dan alasannya dicatat. Kalau langkah render gagal karena
gangguan sesaat, dicoba sekali lagi. Semua tercatat di `out/agent/run.json`.

Pemakaian:
    python3 pipeline/agent/run.py --brief "video 30 detik supra sinematik"
    python3 pipeline/agent/run.py --brief "..." --kering
    python3 pipeline/agent/run.py --dari render        # lanjut dari langkah
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pipeline.agent import plan as planner  # noqa: E402

BOLEH_ULANG = {"render", "suara"}      # gangguan sesaat boleh dicoba lagi
GERBANG = {"gerbang"}


def _jalankan(cmd: list, batas: int) -> tuple:
    mulai = time.time()
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=batas)
    return p.returncode, round(time.time() - mulai, 1), (p.stdout or "")[-4000:], (p.stderr or "")[-2000:]


def _alasan_gagal(nama: str, kode: int, keluar: str) -> str:
    """Ambil alasan nyata dari laporan, bukan 'gagal' generik."""
    kandidat = {
        "gerbang": "logs/video-check/report.json",
        "tabrakan": "logs/tabrakan-check.json",
    }
    berkas = kandidat.get(nama)
    if berkas and os.path.exists(berkas):
        try:
            d = json.load(open(berkas, encoding="utf-8"))
            if d.get("gagal"):
                return "; ".join(d["gagal"])
        except Exception:
            pass
    return f"kode keluar {kode}: {keluar.strip().splitlines()[-1] if keluar.strip() else '-'}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", default="video 30 detik toyota supra sinematik tanpa narasi")
    ap.add_argument("--dari", default=None, help="mulai dari langkah ini")
    ap.add_argument("--kering", action="store_true", help="hanya cetak perintah")
    ap.add_argument("--batas", type=int, default=1800)
    a = ap.parse_args()

    plan = planner.buat(a.brief)
    if plan["masalah"]:
        print("rencana ditolak:", "; ".join(plan["masalah"]))
        sys.exit(2)

    catatan = []
    mulai_dari = a.dari is None
    kode_keluar = 0
    for langkah in plan["langkah"]:
        nama = langkah["nama"]
        if not mulai_dari:
            if nama != a.dari:
                catatan.append({"langkah": nama, "status": "dilewati", "alasan": f"mulai dari {a.dari}"})
                continue
            mulai_dari = True
        if a.kering:
            print(f"[agen] {nama}: {' '.join(langkah['cmd'])}")
            catatan.append({"langkah": nama, "status": "rencana", "cmd": langkah["cmd"]})
            continue

        percobaan = 0
        while True:
            percobaan += 1
            kode, detik, keluar, galat = _jalankan(langkah["cmd"], a.batas)
            if kode == 0 or nama not in BOLEH_ULANG or percobaan > 1:
                break
            catatan.append({"langkah": nama, "status": "ulang",
                            "alasan": _alasan_gagal(nama, kode, galat), "percobaan": percobaan})
        if kode != 0 and langkah.get("opsional"):
            catatan.append({"langkah": nama, "status": "dilewati", "detik": detik,
                            "kode": kode, "alasan": _alasan_gagal(nama, kode, galat)})
            print(f"[agen] {nama}: dilewati (opsional) — {catatan[-1]['alasan']}")
            continue
        status = "selesai" if kode == 0 else "gagal"
        catatan.append({"langkah": nama, "status": status, "detik": detik,
                        "kode": kode, "percobaan": percobaan,
                        "alasan": None if kode == 0 else _alasan_gagal(nama, kode, galat)})
        print(f"[agen] {nama}: {status} ({detik} dtk)")
        if kode != 0:
            kode_keluar = 1
            break

    laporan = {"brief": a.brief, "rencana": plan, "catatan": catatan,
               "selesai": kode_keluar == 0, "waktu": time.strftime("%Y-%m-%dT%H:%M:%S")}
    os.makedirs("out/agent", exist_ok=True)
    with open("out/agent/run.json", "w", encoding="utf-8") as f:
        json.dump(laporan, f, ensure_ascii=False, indent=2)

    baris = ["# Jalannya agen", "", "| Langkah | Status | Detik | Alasan |", "|---|---|---|---|"]
    for c in catatan:
        baris.append(f"| {c['langkah']} | {c['status']} | {c.get('detik', '-')} | {c.get('alasan') or '-'} |")
    with open("out/agent/run.md", "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")
    if a.kering:
        print("[agen] rencana tercetak (mode kering: tidak ada perintah yang dijalankan); "
              "laporan out/agent/run.md")
    else:
        print(f"[agen] {'selesai semua' if kode_keluar == 0 else 'berhenti di langkah gagal'}; "
              f"laporan out/agent/run.md")
    sys.exit(kode_keluar)


if __name__ == "__main__":
    main()
