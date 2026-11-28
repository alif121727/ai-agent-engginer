"""Bikin narasi bersuara dari data/tagline.json, lalu tempelkan ke video.

Suara dihasilkan lewat pipeline/voice/tts.py (dipilih mesin yang lolos WER),
diletakkan di awal tiap scene, dan mesin video dikecilkan (ducking) saat narasi
berbunyi. Videonya TIDAK dirender ulang: hanya audio yang diganti.

    python3 pipeline/video/narasi.py --video out/video/hero.mp4 \
        --out out/video/hero-narasi.mp4
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pipeline.voice import tts  # noqa: E402

SR = 48000
DUCK_DB = -12.0
TARGET_NARASI_DB = -16.0  # RMS tiap kalimat, supaya tidak ada yang tenggelam


def _ffmpeg() -> str:
    lokal = "/workspace/tools/bin/ffmpeg"
    return lokal if os.path.exists(lokal) else "ffmpeg"


def _baca(path: str, sr: int = SR) -> np.ndarray:
    raw = subprocess.run([_ffmpeg(), "-v", "error", "-i", path, "-f", "f32le",
                          "-ac", "1", "-ar", str(sr), "-"], capture_output=True)
    if not raw.stdout:
        raise RuntimeError(f"gagal membaca audio {path}")
    return np.frombuffer(raw.stdout, dtype=np.float32).copy()


def _awal_scene(tanda) -> float:
    """'0-6' -> 0.0 · '6-12' -> 6.0"""
    if isinstance(tanda, (int, float)):
        return float(tanda)
    return float(str(tanda).split("-")[0])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="out/video/hero.mp4")
    ap.add_argument("--tagline", default="data/tagline.json")
    ap.add_argument("--out", default="out/video/hero-narasi.mp4")
    ap.add_argument("--tone", default="santai")
    ap.add_argument("--kerja", default="out/audio/narasi")
    a = ap.parse_args()

    os.makedirs(a.kerja, exist_ok=True)
    data = json.load(open(a.tagline, encoding="utf-8"))
    durasi = float(subprocess.run(
        [_ffmpeg().replace("ffmpeg", "ffprobe") if os.path.basename(_ffmpeg()).startswith("ffmpeg") else "ffprobe",
         "-v", "error", "-show_entries", "format=duration", "-of",
         "default=nw=1:nk=1", a.video], capture_output=True, text=True).stdout.strip())

    trek = np.zeros(int(durasi * SR) + SR, dtype=np.float32)
    laporan = []
    for i, scene in enumerate(data["scene"], 1):
        teks = scene["teks"]
        klip = os.path.join(a.kerja, f"scene-{i}.mp3")
        hasil = tts.synth(teks, klip, tone=a.tone)
        audio = _baca(klip)
        rms = float(np.sqrt(np.mean(audio ** 2))) or 1e-6
        audio = audio * (10 ** (TARGET_NARASI_DB / 20) / rms)
        audio = np.clip(audio, -0.98, 0.98)
        mulai = int(_awal_scene(scene["t"]) * SR)
        akhir = min(len(trek), mulai + len(audio))
        trek[mulai:akhir] += audio[: akhir - mulai]
        laporan.append({"scene": i, "t": scene["t"], "teks": teks,
                        "engine": hasil["engine"],
                        "validasi": hasil.get("validasi", {}),
                        "detik": round(len(audio) / SR, 2)})
        print(f"[narasi] {i} {hasil['engine']} WER={hasil.get('validasi', {}).get('wer')} "
              f"{len(audio)/SR:.2f} dtk")

    np.clip(trek, -1.0, 1.0, out=trek)
    wav_narasi = os.path.join(a.kerja, "narasi.wav")

    # Tulis WAV mono 16-bit tanpa dependensi tambahan.
    import wave
    pcm = (trek * 32767).astype("<i2")
    with wave.open(wav_narasi, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

    # Mesin dikecilkan saat narasi berbunyi (ducking), lalu dicampur.
    # Rata-rata bergerak membuat ducking cuma separuh; pakai "ada suara dalam
    # 0,35 dtk terakhir" lalu dihaluskan 50 ms supaya rampasnya tidak klik.
    bobot = (np.abs(trek) > 0.01).astype(np.float32)
    lebar = int(0.35 * SR)
    aktif = (np.convolve(bobot, np.ones(lebar), mode="same") > 0).astype(np.float32)
    rampas = int(0.05 * SR)
    halus = np.convolve(aktif, np.ones(rampas) / rampas, mode="same")
    gain = 10 ** ((DUCK_DB * halus) / 20.0)

    engine = _baca_audio_stereo(a.video)
    n = min(len(engine), int(durasi * SR))
    g = np.clip(gain[:n], 10 ** (DUCK_DB / 20), 1.0)
    campur = engine[:n] * g[:, None] + np.stack([trek[:n], trek[:n]], axis=1)
    puncak = float(np.max(np.abs(campur))) or 1.0
    if puncak > 0.95:
        campur *= 0.95 / puncak

    campur_wav = os.path.join(a.kerja, "campur.wav")
    _tulis_wav_stereo(campur_wav, campur)

    subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", a.video, "-i", campur_wav,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", a.out], check=True)

    laporan_path = os.path.join(a.kerja, "laporan.json")
    json.dump(laporan, open(laporan_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"[narasi] selesai: {a.out} ({os.path.getsize(a.out)/1e6:.1f} MB), "
          f"laporan: {laporan_path}")


def _baca_audio_stereo(path: str, sr: int = SR) -> np.ndarray:
    raw = subprocess.run([_ffmpeg(), "-v", "error", "-i", path, "-f", "f32le",
                          "-ac", "2", "-ar", str(sr), "-"], capture_output=True)
    if not raw.stdout:
        raise RuntimeError(f"gagal membaca audio {path}")
    return np.frombuffer(raw.stdout, dtype=np.float32).reshape(-1, 2).copy()


def _tulis_wav_stereo(path: str, data: np.ndarray, sr: int = SR) -> None:
    import wave
    pcm = (np.clip(data, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(path, "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    main()
