"""Uji orkestrasi agen: rencana ditolak kalau melanggar batas, langkahnya nyata,
dan mode kering tidak menjalankan apa pun.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, ".")
from pipeline.agent import plan as planner  # noqa: E402

HASIL = []


def catat(nama: str, ket: str, lulus: bool, bukti: str) -> None:
    HASIL.append({"nama": nama, "ket": ket, "lulus": lulus, "bukti": bukti})


def main() -> None:
    # 1) brief di bawah 30 detik harus ditolak
    p1 = planner.buat("video 12 detik supra sinematik", keluar="/tmp/plan-tolak.json")
    catat("batas durasi", "brief 12 dtk dinaikkan ke 30 + dicatat",
          p1["durasi"] == 30.0 and any("dinaikkan" in c for c in p1["catatan"]),
          f"durasi {p1['durasi']}, catatan: {p1['catatan']}")

    # 2) brief sah: langkah lengkap tanpa narasi
    p2 = planner.buat("video 30 detik supra sinematik tanpa narasi", keluar="/tmp/plan-sah.json")
    nama = [l["nama"] for l in p2["langkah"]]
    catat("urutan langkah", "naskah→render→gerbang→tabrakan→situs→kirim",
          nama == ["naskah", "render", "gerbang", "tabrakan", "situs", "kirim"], " > ".join(nama))
    catat("tanpa narasi", "langkah suara tidak dijadwalkan", "suara" not in nama, str(nama))
    render_cmd = next(l["cmd"] for l in p2["langkah"] if l["nama"] == "render")
    catat("model brief", "model & tone dibaca dari kalimat, dan dipakai perintah render",
          p2["model"] == "toyota-gr-supra" and p2["tone"] == "sinematik"
          and "--model" in render_cmd and "toyota-gr-supra" in render_cmd,
          f"{p2['model']} / {p2['tone']} / {' '.join(render_cmd)}")

    # 3) kalau narasi diminta, langkah suara masuk setelah naskah
    p3 = planner.buat("video 30 detik supra dengan narasi", keluar="/tmp/plan-narasi.json")
    nama3 = [l["nama"] for l in p3["langkah"]]
    catat("narasi", "langkah suara dijadwalkan", nama3[:2] == ["naskah", "suara"], " > ".join(nama3))

    # 4) mode kering: perintah dicetak, tidak dijalankan
    subprocess.run([sys.executable, "pipeline/agent/run.py", "--brief",
                    "video 30 detik supra sinematik tanpa narasi", "--kering"],
                   capture_output=True, text=True, timeout=120)
    laporan = json.load(open("out/agent/run.json", encoding="utf-8"))
    status = [c["status"] for c in laporan["catatan"]]
    catat("mode kering", "semua langkah berstatus rencana, tidak dieksekusi",
          set(status) == {"rencana"} and laporan["selesai"], str(status))

    # 5) --dari: langkah sebelumnya ditandai dilewati
    subprocess.run([sys.executable, "pipeline/agent/run.py", "--brief",
                    "video 30 detik supra sinematik tanpa narasi", "--kering",
                    "--dari", "situs"], capture_output=True, text=True, timeout=120)
    laporan = json.load(open("out/agent/run.json", encoding="utf-8"))
    lewat = [c["langkah"] for c in laporan["catatan"] if c["status"] == "dilewati"]
    catat("lanjut dari langkah", "langkah sebelum --dari ditandai dilewati",
          lewat == ["naskah", "render", "gerbang", "tabrakan"], str(lewat))

    lulus = sum(1 for h in HASIL if h["lulus"])
    os.makedirs("logs", exist_ok=True)
    with open("logs/agent-check.json", "w", encoding="utf-8") as f:
        json.dump({"lulus": lulus, "total": len(HASIL), "butir": HASIL}, f, ensure_ascii=False, indent=2)
    for h in HASIL:
        print(("LULUS " if h["lulus"] else "GAGAL ") + f"{h['nama']}: {h['bukti']}")
    print(f"agen: {lulus}/{len(HASIL)} lulus")
    sys.exit(0 if lulus == len(HASIL) else 1)


if __name__ == "__main__":
    main()
