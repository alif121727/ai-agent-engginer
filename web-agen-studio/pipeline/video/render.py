"""Render frame-by-frame ke mp4. Tidak ada slideshow: setiap frame digambar ulang.

Contoh:
    python3 pipeline/video/render.py --model toyota-gr-supra --dur 5 --out out/video/preview.mp4
    python3 pipeline/video/render.py --model toyota-gr-supra --dur 30 --out out/video/hero.mp4
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pipeline.video.scenes import SceneGraph  # noqa: E402
from pipeline.voice.tts import synth as synth_speech  # noqa: E402

ASPECTS = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080)}


def ffmpeg_bin() -> str:
    lokal = "/workspace/tools/bin/ffmpeg"
    return lokal if os.path.exists(lokal) else "ffmpeg"


def _box(x: np.ndarray, k: int) -> np.ndarray:
    """Lowpass kotak (moving average) lewat cumsum: cepat untuk 1,4 juta sampel."""
    if k <= 1:
        return x
    c = np.cumsum(np.concatenate([np.zeros(1, dtype=x.dtype), x]))
    y = (c[k:] - c[:-k]) / k
    pad_a = np.full(k // 2, y[0], dtype=x.dtype)
    pad_b = np.full(len(x) - len(y) - k // 2, y[-1], dtype=x.dtype)
    return np.concatenate([pad_a, y, pad_b])


def _band(x: np.ndarray, rendah: int, tinggi: int) -> np.ndarray:
    """Bandpass kasar: dua lowpass dikurangkan."""
    return _box(x, rendah) - _box(x, tinggi)


def build_audio(path: str, dur: float, speed_profile: np.ndarray, fps: int) -> None:
    """Sound design mesin + ban + angin + kota + mobil lewat (stereo).

    Semua dibangun dari kurva kecepatan yang sama dengan gambarnya, jadi suara
    tidak pernah lepas dari gerak: rpm naik-turun mengikuti gigi, desis ban dan
    angin ikut kecepatan, dan setiap mobil yang disalip punya whoosh sendiri
    yang bergeser dari kiri ke kanan.
    """
    sr = 48000
    n = int(dur * sr)
    t = np.arange(n, dtype=np.float32) / sr
    rng = np.random.default_rng(11)

    # Kecepatan halus (box 40 ms) supaya tidak ada suara "tangga" per frame.
    tf = np.arange(len(speed_profile), dtype=np.float32) / fps
    v = np.interp(t, tf, speed_profile).astype(np.float32)
    v = np.clip(_box(v, int(0.040 * sr)), 0.0, 1.0)

    # ---- mesin: rpm per gigi, tangga gigi memberi karakter ----
    gigi = np.array([0.00, 0.30, 0.54, 0.76, 0.92, 1.01], dtype=np.float32)
    k = np.clip(np.searchsorted(gigi, v, side="right") - 1, 0, len(gigi) - 2)
    frac = (v - gigi[k]) / (gigi[k + 1] - gigi[k])
    # Gigi tinggi menurunkan rpm: di gigi 5 mesin tidak berteriak.
    rpm = (1350.0 + 4650.0 * frac) * (1.0 - 0.10 * k)
    firing = rpm / 60.0 * 3.0
    phase = 2 * np.pi * np.cumsum(firing) / sr
    nada = (0.50 * np.sin(phase)
            + 0.26 * np.sin(2 * phase + 0.4)
            + 0.13 * np.sin(3 * phase + 1.1)
            + 0.07 * np.sin(4.5 * phase + 0.2))
    mesin = np.tanh(nada * 1.7).astype(np.float32) * (0.10 + 0.24 * v)
    # Getaran bodi: nada rendah yang terasa, bukan terdengar.
    mesin += (0.030 + 0.045 * v) * np.sin(2 * np.pi * 58.0 * t + 0.7 * np.sin(2 * np.pi * 2.3 * t))
    # Tarikan udara masuk: derau yang mengikuti bukaan gas.
    hisap = _band(rng.standard_normal(n).astype(np.float32), 6, 26) * (0.05 + 0.16 * v)

    # ---- ban & angin ----
    ban_l = _box(rng.standard_normal(n).astype(np.float32), 6) * 0.55 + _box(
        rng.standard_normal(n).astype(np.float32), 34) * 0.45
    ban_r = _box(rng.standard_normal(n).astype(np.float32), 7) * 0.55 + _box(
        rng.standard_normal(n).astype(np.float32), 36) * 0.45
    ban_l *= 0.115 * v ** 1.3
    ban_r *= 0.115 * v ** 1.3
    angin_l = _box(rng.standard_normal(n).astype(np.float32), 220) * 0.22 * v ** 1.9
    angin_l += _box(rng.standard_normal(n).astype(np.float32), 60) * 0.05 * v ** 2.2
    angin_r = _box(rng.standard_normal(n).astype(np.float32), 240) * 0.22 * v ** 1.9
    angin_r += _box(rng.standard_normal(n).astype(np.float32), 66) * 0.05 * v ** 2.2

    # ---- kota: dengung jauh + derau lalu lintas ----
    kota = (0.004 * np.sin(2 * np.pi * 58.0 * t)
            + 0.003 * np.sin(2 * np.pi * 87.5 * t + 1.2)
            + _box(rng.standard_normal(n).astype(np.float32), 900) * 0.014)

    # Haas: kanal kanan tertinggal 9 sampel -> mesin terasa lebar, bukan mono.
    mesin_r = np.concatenate([np.zeros(9, dtype=np.float32), mesin[:-9]])
    hisap_r = np.concatenate([np.zeros(5, dtype=np.float32), hisap[:-5]])
    kiri = mesin * 0.95 + hisap * 0.85 + ban_l + angin_l + kota
    kanan = mesin_r * 0.95 + hisap_r * 0.85 + ban_r + angin_r + kota

    # ---- mobil lewat: whoosh ber-pan, sinkron jadwal lalu lintas ----
    from pipeline.video import traffic  # impor lokal: hindari siklus modul
    lewat = [(tp, lane, 0.55) for tp, lane in traffic.lewat(dur, fps)]
    for tp, lane, amp in lewat:
        if not (0.0 < tp < dur):
            continue
        panjang = 0.9
        i0 = int(max(0, (tp - panjang / 2) * sr))
        i1 = int(min(n, (tp + panjang / 2) * sr))
        if i1 - i0 < sr // 10:
            continue
        seg = rng.standard_normal(i1 - i0).astype(np.float32)
        seg = _band(seg, 4, 14)
        u = np.linspace(-1.0, 1.0, i1 - i0, dtype=np.float32)
        env = np.exp(-(u ** 2) * 3.2) * amp
        seg *= env
        # Lane 0 di kiri, lane 2 di kanan (hero di lane 1).
        pan = {0: 0.30, 1: 0.5, 2: 0.70}.get(int(lane), 0.5)
        kiri[i0:i1] += seg * float(np.cos(pan * np.pi / 2)) * 1.4
        kanan[i0:i1] += seg * float(np.sin(pan * np.pi / 2)) * 1.4

    # ---- ruang: tiga pantulan pendek seperti jalan diapit gedung ----
    for delay, gain in ((0.031, 0.18), (0.047, 0.12), (0.073, 0.08)):
        d = int(delay * sr)
        kiri[d:] += kiri[:-d] * gain
        kanan[d:] += kanan[:-d] * gain

    # ---- master: lembut, seimbang, tanpa klik di ujung ----
    st = np.stack([kiri, kanan], axis=1)
    st = np.tanh(st * 1.1) / 1.1
    rms = float(np.sqrt(np.mean(st ** 2))) or 1e-6
    st *= 10 ** (-16.0 / 20.0) / rms
    puncak = float(np.max(np.abs(st))) or 1e-6
    if puncak > 0.95:
        st *= 0.95 / puncak
    ramp = int(0.6 * sr)
    st[:ramp] *= np.linspace(0.0, 1.0, ramp)[:, None]
    tail = int(min(1.8, dur / 2) * sr)
    st[-tail:] *= np.linspace(1.0, 0.0, tail)[:, None]

    pcm16 = (np.clip(st, -1.0, 1.0) * 32000).astype(np.int16)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm16.tobytes())


def sidik_sumber(extra: dict) -> str:
    """Hash isi modul yang menentukan gambar, bukan stempel waktu file."""
    h = hashlib.sha1()
    for berkas in ("pipeline/video/mesh.py", "pipeline/video/scenes.py",
                   "pipeline/video/traffic.py"):
        with open(berkas, "rb") as f:
            h.update(f.read())
    h.update(json.dumps(extra, sort_keys=True).encode())
    return h.hexdigest()[:10]


def _segmen_utuh(path: str) -> bool:
    """Segmen dianggap selesai hanya jika ffprobe bisa membacanya."""
    r = subprocess.run([ffmpeg_bin().replace("ffmpeg", "ffprobe") if "ffmpeg" in ffmpeg_bin() else "ffprobe",
                        "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
    try:
        return r.returncode == 0 and float(r.stdout.strip()) > 0.05
    except ValueError:
        return False


def encode_segment(seg_path: str, graph: SceneGraph, start: int, end: int, fps: int, crf: int, preset: str, W: int, H: int) -> None:
    cmd = [
        ffmpeg_bin(), "-v", "error", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-crf", str(crf), "-preset", preset,
        "-pix_fmt", "yuv420p", seg_path + ".tmp.mp4",
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(start, end):
        proc.stdin.write(graph.render_frame(i).tobytes())
        if i % fps == 0:
            print(f"[video] frame {i}/{end}", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit("ffmpeg gagal saat menulis segmen")
    # Tulis atomik: segmen yang terpotong karena proses dibunuh tidak boleh
    # dianggap selesai. Tanpa ini resume memakai berkas rusak (T19 gagal).
    os.replace(seg_path + ".tmp.mp4", seg_path)


def concat_segments(parts: list, out: str) -> None:
    listfile = out + ".concat.txt"
    with open(listfile, "w") as f:
        for p in parts:
            f.write(f"file '{os.path.abspath(p)}'\n")
    res = subprocess.run(
        [ffmpeg_bin(), "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", listfile, "-c", "copy", out]
    )
    os.remove(listfile)
    if res.returncode != 0:
        sys.exit("ffmpeg gagal menggabungkan segmen")


def mix_final(engine: str, narasi: str, mulai: float, out_wav: str) -> None:
    """Mesin + (opsional) narasi. Narasi hanya ada kalau diminta."""
    if narasi:
        delay = int(mulai * 1000)
        filt = (
            f"[1:a]adelay={delay}|{delay},volume=1.0[vox];"
            "[0:a][vox]amix=inputs=2:duration=first:normalize=0,"
            "loudnorm=I=-16:TP=-1.5:LRA=11[a]"
        )
        cmd = [ffmpeg_bin(), "-v", "error", "-y", "-i", engine, "-i", narasi,
               "-filter_complex", filt, "-map", "[a]", "-ar", "48000", "-ac", "2", out_wav]
    else:
        cmd = [ffmpeg_bin(), "-v", "error", "-y", "-i", engine,
               "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "2", out_wav]
    if subprocess.run(cmd).returncode != 0:
        sys.exit("ffmpeg gagal menyiapkan audio akhir")


def mux_audio(video: str, audio: str, out: str) -> None:
    res = subprocess.run(
        [ffmpeg_bin(), "-v", "error", "-y", "-i", video, "-i", audio,
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
         "-movflags", "+faststart", out]
    )
    if res.returncode != 0:
        sys.exit("ffmpeg gagal mux audio")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None, help="id dari data/mobil.json")
    ap.add_argument("--mobil", default="data/mobil.json")
    ap.add_argument("--out", default="out/video/hero.mp4")
    ap.add_argument("--dur", type=float, default=30.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--aspect", default="16:9", choices=list(ASPECTS))
    ap.add_argument("--chunk", type=int, default=120, help="frame per segmen (resume)")
    ap.add_argument("--crf", type=int, default=20)
    ap.add_argument("--preset", default="medium")
    ap.add_argument("--no-audio", action="store_true")
    # Narasi TIDAK pernah dibuat tanpa permintaan eksplisit.
    ap.add_argument("--narasi", default=None, help="teks narasi (kosong = tanpa suara orang)")
    ap.add_argument("--narasi-mulai", type=float, default=2.0)
    args = ap.parse_args()

    models = json.load(open(args.mobil))["models"]
    model = next((m for m in models if m["id"] == args.model), None) if args.model else next(
        (m for m in models if m.get("default")), models[0]
    )
    if model is None:
        sys.exit(f"model '{args.model}' tidak ditemukan di {args.mobil}")
    others = [m for m in models if m["id"] != model["id"]]

    W, H = ASPECTS[args.aspect]
    total = int(round(args.dur * args.fps))
    graph = SceneGraph(model, others, W, H, args.fps, args.dur, root=".")

    out_dir = os.path.dirname(args.out) or "."
    os.makedirs(out_dir, exist_ok=True)
    parts_dir = args.out + ".parts"
    os.makedirs(parts_dir, exist_ok=True)

    # Sidik sumber: segmen lama tidak boleh dipakai kalau mesh/scene/traffic
    # berubah — dulu resume diam-diam memakai frame dari kode versi lama.
    sidik = sidik_sumber({"model": model["id"], "w": W, "h": H, "fps": args.fps,
                          "dur": args.dur, "chunk": args.chunk})
    print(f"[video] sidik sumber {sidik}", flush=True)

    parts = []
    for ci, start in enumerate(range(0, total, args.chunk)):
        end = min(total, start + args.chunk)
        seg = os.path.join(parts_dir, f"{sidik}-{ci:04d}.mp4")
        parts.append(seg)
        if os.path.exists(seg) and _segmen_utuh(seg):
            print(f"[video] segmen {ci} sudah ada, lanjut (resume)", flush=True)
            continue
        if os.path.exists(seg):
            print(f"[video] segmen {ci} rusak, dibuat ulang", flush=True)
            os.remove(seg)
        encode_segment(seg, graph, start, end, args.fps, args.crf, args.preset, W, H)

    narasi_info = None
    silent = args.out + ".silent.mp4"
    concat_segments(parts, silent)

    if args.no_audio:
        shutil.move(silent, args.out)
    else:
        engine_wav = os.path.join("out", "audio", os.path.basename(args.out) + ".wav")
        build_audio(engine_wav, args.dur, graph.travel / max(1.0, float(graph.travel.max() or 1.0)), args.fps)
        narasi_info = None
        narasi_file = ""
        if args.narasi:
            narasi_file = os.path.join("out", "audio", os.path.basename(args.out) + ".narasi.mp3")
            narasi_info = synth_speech(args.narasi, narasi_file, tone="formal")
            print(f"[narasi] {narasi_info['engine']} · WER {narasi_info.get('validasi', {}).get('wer')}")
        final_wav = os.path.join("out", "audio", os.path.basename(args.out) + ".final.wav")
        mix_final(engine_wav, narasi_file, args.narasi_mulai, final_wav)
        mux_audio(silent, final_wav, args.out)
        os.remove(silent)

    shutil.rmtree(parts_dir, ignore_errors=True)
    size = os.path.getsize(args.out)
    meta = {
        "model": model["id"],
        "modelName": model["name"],
        "sidikSumber": sidik,
        "dur": args.dur,
        "fps": args.fps,
        "aspect": args.aspect,
        "width": W,
        "height": H,
        "frames": total,
        "out": args.out,
        "bytes": size,
        "narasi": args.narasi,
        "narasiEngine": (narasi_info or {}).get("engine"),
        "narasiWer": ((narasi_info or {}).get("validasi") or {}).get("wer"),
        # Asal-usul gambar, ditulis apa adanya. Renderer ini menyusun mesh
        # datar; menyebutnya fotoreal adalah klaim palsu, dan tidak ada
        # penyedia video berbayar yang dipakai di jalur ini.
        "video_provider": "prosedural",
        "renderer": "mesh_datar_prosedural",
        "photoreal": False,
        "fallback_reason": "missing_paid_video_key",
    }
    with open(args.out + ".meta.json", "w") as f:
        json.dump(meta, f, indent=2)
    print(f"[video] DONE {args.out} ({size/1e6:.1f} MB, {total} frame)")


if __name__ == "__main__":
    main()
