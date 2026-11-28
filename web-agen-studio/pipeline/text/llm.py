"""Naskah dari model lokal (llama.cpp + GGUF), untuk saat API berbayar tidak bisa dipakai.

Model: assets/llm/qwen2.5-1.5b-instruct-q4_k_m.gguf (Qwen2.5-1.5B-Instruct, Q4_K_M).
Jalur ini dipakai kalau API berbayar tidak ada atau saldonya habis (429).
Semua keluaran diperiksa sebelum ditulis: panjang baris, jumlah scene, dan
larangan angka yang tidak ada di data mobil.

    python3 pipeline/text/llm.py --cetak
    python3 pipeline/text/llm.py --out data/tagline.json
"""
import argparse
import json
import os
import re
import sys

# Model besar dipakai kalau ada; 1,5B hanya cadangan supaya mesin tetap bisa
# jalan di RAM kecil.
MODEL_BESAR = "assets/llm/qwen2.5-7b-instruct-q4_k_m.gguf"
MODEL = os.environ.get("LLM_LOKAL") or (
    MODEL_BESAR if os.path.exists(MODEL_BESAR) else "assets/llm/qwen2.5-1.5b-instruct-q4_k_m.gguf")
MAKS_HURUF = 58
JUMLAH_SCENE = 5


def tersedia() -> bool:
    if not os.path.exists(MODEL):
        return False
    try:
        import llama_cpp  # noqa: F401
    except Exception:  # noqa: BLE001
        return False
    return True


_proses = None


def _muat():
    global _proses
    if _proses is None:
        from llama_cpp import Llama
        _proses = Llama(model_path=MODEL, n_ctx=1024, n_threads=max(2, (os.cpu_count() or 4) // 2),
                        verbose=False)
    return _proses


def _prompt(mobil: dict, tone: str) -> str:
    panggilan = "kamu" if tone == "santai" else "Anda"
    nama = mobil.get("name", "mobil")
    return (
        "Contoh bentuk keluaran (BENTUK saja, jangan disalin):\n"
        '{"scene": ["Malam mulai dan mesin menyala.", "Lampu kota berderet di kaca.", '
        '"Satu per satu terlewati.", "Jalan kini lapang.", "Pelan saja, tidak usah buru-buru."], '
        '"tagline": "Jalan malam, tanpa buru-buru."}\n\n'
        f"Sekarang tulis untuk mobil {nama}, suasana jalan kota malam, video 30 detik, "
        "tanpa narasi suara.\n"
        f"Syarat: tepat 5 baris cerita berurutan (pembuka, jalan, menyalip, sendirian, penutup); "
        f"tiap baris maksimal {MAKS_HURUF} karakter; tanpa angka; tanpa tenaga kuda atau "
        f"kecepatan; tanpa merek lain; sapaan '{panggilan}'.\n"
        "Balas JSON saja."
    )


def _bersih(teks: str) -> str:
    return re.sub(r"\s+", " ", teks).strip(' ."\'')


def periksa(hasil: dict, mobil: dict) -> list:
    """Kembalikan daftar alasan penolakan; kosong berarti lolos."""
    alasan = []
    scene = hasil.get("scene") or []
    if len(scene) != JUMLAH_SCENE:
        alasan.append(f"jumlah scene {len(scene)}, harus {JUMLAH_SCENE}")
    angka_boleh = set(re.findall(r"\d+", json.dumps(mobil)))
    for i, baris in enumerate(scene, 1):
        if not baris:
            alasan.append(f"scene {i} kosong")
        if len(baris) > MAKS_HURUF:
            alasan.append(f"scene {i} {len(baris)} karakter (maks {MAKS_HURUF})")
        for angka in re.findall(r"\d+", baris):
            if angka not in angka_boleh:
                alasan.append(f"scene {i} memuat angka {angka} di luar data mobil")
    tagline = hasil.get("tagline") or ""
    if not tagline:
        alasan.append("tagline kosong")
    elif len(tagline) > MAKS_HURUF:
        alasan.append(f"tagline {len(tagline)} karakter")
    return alasan


def _ambil_json(teks: str) -> str:
    """Ambil objek JSON pertama yang kurung kurawalnya seimbang.

    Model kecil kadang menulis dua objek berurutan; regex kurung-kurawal
    rakus akan menangkap keduanya lalu gagal di json.loads.
    """
    mulai = teks.find("{")
    if mulai < 0:
        raise RuntimeError(f"model tidak mengembalikan JSON: {teks[:200]!r}")
    dalam_string, kedalaman = False, 0
    for i in range(mulai, len(teks)):
        c = teks[i]
        if c == '"' and teks[i - 1] != "\\":
            dalam_string = not dalam_string
        elif not dalam_string:
            if c == "{":
                kedalaman += 1
            elif c == "}":
                kedalaman -= 1
                if kedalaman == 0:
                    return teks[mulai:i + 1]
    raise RuntimeError(f"JSON tidak tertutup: {teks[:200]!r}")


def buat(mobil: dict, tone: str = "santai", maks_token: int = 320) -> dict:
    llm = _muat()
    keluaran = llm.create_chat_completion(
        messages=[{"role": "system", "content": "Kamu penulis teks layar video. "
                                                 "Balas JSON saja, tanpa penjelasan."},
                  {"role": "user", "content": _prompt(mobil, tone)}],
        max_tokens=maks_token, temperature=0.7, top_p=0.9)
    mentah = keluaran["choices"][0]["message"]["content"] or ""
    data = json.loads(_ambil_json(mentah))
    hasil = {"tagline": _bersih(data.get("tagline", "")),
             "scene": [_bersih(s) for s in data.get("scene", [])]}
    hasil["alasan_tolak"] = periksa(hasil, mobil)
    return hasil


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mobil", default="data/mobil.json")
    ap.add_argument("--id", default="toyota-gr-supra")
    ap.add_argument("--tone", default="santai")
    ap.add_argument("--out", default="")
    ap.add_argument("--cetak", action="store_true")
    a = ap.parse_args()

    if not tersedia():
        sys.exit(f"model lokal tidak siap: {MODEL} atau llama-cpp-python tidak ada")
    daftar = json.load(open(a.mobil, encoding="utf-8"))["models"]
    mobil = next((m for m in daftar if m["id"] == a.id), daftar[0])

    hasil, percobaan = None, 0
    while percobaan < 3:
        percobaan += 1
        hasil = buat(mobil, tone=a.tone)
        if not hasil["alasan_tolak"]:
            break
        print(f"percobaan {percobaan} ditolak: {'; '.join(hasil['alasan_tolak'])}")
    hasil["percobaan"] = percobaan
    if a.cetak or not a.out:
        print(json.dumps(hasil, ensure_ascii=False, indent=2))
    if hasil["alasan_tolak"]:
        sys.exit("ditolak: " + "; ".join(hasil["alasan_tolak"]))
    if a.out:
        lama = {}
        if os.path.exists(a.out):
            lama = json.load(open(a.out, encoding="utf-8"))
        lama_scene = lama.get("scene", [])
        hasil["sumber"] = "llm-lokal:qwen2.5-1.5b-instruct-q4_k_m"
        hasil["scene"] = [
            {"t": (lama_scene[i].get("t") if i < len(lama_scene) else (i + 1) * 5),
             "teks": teks}
            for i, teks in enumerate(hasil["scene"])
        ]
        json.dump(hasil, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print(f"ditulis: {a.out}")


if __name__ == "__main__":
    main()
