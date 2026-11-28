"""Rencana kerja dari sebuah brief, diperiksa sebelum dijalankan.

Brief boleh datang dari user (JSON/teks) atau dari LLM lokal. Yang penting:
rencana punya batas yang jelas dan setiap langkah punya perintah nyata —
bukan daftar centang.
"""
import json
import os

DUR_MIN = 30.0
MODEL_BOLEH = ("toyota-gr-supra", "porsche-911-gt3", "nissan-gt-r")
TONE_BOLEH = ("santai", "tegas", "hangat", "energik", "sinematik")


def dari_teks(brief: str) -> dict:
    """Tebak isi brief dari kalimat bebas. Tidak ada sihir: pola eksplisit."""
    b = brief.lower()
    model = next((m for m in MODEL_BOLEH if m.split("-")[-1] in b or m in b), MODEL_BOLEH[0])
    tone = next((t for t in TONE_BOLEH if t in b), "sinematik")
    diminta = DUR_MIN
    for kata in b.replace("detik", " dtk").split():
        if kata.isdigit() and 5 <= int(kata) <= 600:
            diminta = float(kata)
    dur = max(DUR_MIN, diminta)
    ingin_narasi = any(k in b for k in ("narasi", "suara", "voice"))
    if any(k in b for k in ("tanpa narasi", "tanpa suara", "no narration", "no voice")):
        ingin_narasi = False
    catatan = []
    if diminta < DUR_MIN:
        catatan.append(f"durasi {diminta:.0f} dtk dinaikkan ke minimum {DUR_MIN:.0f} dtk")
    return {"model": model, "tone": tone, "durasi": dur, "narasi": ingin_narasi,
            "brief": brief.strip(), "catatan": catatan}


def periksa(plan: dict) -> list:
    """Daftar masalah; kosong berarti rencana sah."""
    masalah = []
    if plan.get("model") not in MODEL_BOLEH:
        masalah.append(f"model {plan.get('model')!r} tidak ada di data mobil")
    if plan.get("tone") not in TONE_BOLEH:
        masalah.append(f"tone {plan.get('tone')!r} tidak dikenal")
    if float(plan.get("durasi", 0)) < DUR_MIN:
        masalah.append(f"durasi {plan.get('durasi')} kurang dari minimum {DUR_MIN} dtk")
    if not str(plan.get("brief", "")).strip():
        masalah.append("brief kosong: tidak ada yang bisa dikerjakan")
    return masalah


# (nama, keterangan, perintah, opsional?) — langkah opsional tidak memblokir
# hasil utama kalau gagal, tapi alasannya tetap dicatat.
LANGKAH = [
    ("naskah", "tulis naskah per scene", ["python3", "pipeline/text/llm.py", "--cetak"], True),
    ("suara", "buat narasi + validasi WER", ["python3", "pipeline/video/narasi.py"], True),
    ("render", "render 900 frame jadi video",
     ["python3", "pipeline/video/render.py", "--model", "{model}", "--dur", "{durasi}",
      "--out", "out/video/hero.mp4"], False),
    ("gerbang", "gerbang gerak video", ["python3", "tests/check_video.py"], False),
    ("tabrakan", "gerbang tabrakan 900 frame", ["python3", "tests/check_tabrakan.py"], False),
    ("situs", "bangun + audit halaman", ["python3", "pipeline/build/build_site.py"], False),
    ("kirim", "dry-run deploy + manifest", ["python3", "pipeline/deploy/dry_run.py"], False),
]


def langkah_untuk(plan: dict) -> list:
    """Langkah yang relevan: narasi hanya kalau diminta."""
    dur = plan["durasi"]
    dur_teks = str(int(dur)) if float(dur).is_integer() else str(dur)
    hasil = []
    for nama, ket, cmd, opsional in LANGKAH:
        if nama == "suara" and not plan.get("narasi"):
            continue
        hasil.append({"nama": nama, "ket": ket, "opsional": opsional,
                      "cmd": [c.replace("{durasi}", dur_teks).replace("{model}", plan["model"])
                              for c in cmd]})
    return hasil


def buat(brief: str, keluar: str = "out/agent/plan.json") -> dict:
    plan = dari_teks(brief)
    masalah = periksa(plan)
    plan["masalah"] = masalah
    plan["langkah"] = langkah_untuk(plan) if not masalah else []
    os.makedirs(os.path.dirname(keluar), exist_ok=True)
    with open(keluar, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)
    return plan


if __name__ == "__main__":
    import sys
    teks = " ".join(sys.argv[1:]) or "video 30 detik toyota supra sinematik tanpa narasi"
    p = buat(teks)
    print(json.dumps(p, ensure_ascii=False, indent=2))
