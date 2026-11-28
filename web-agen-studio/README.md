> **Ringkasan semua dalam satu berkas: [`RANGKUMAN.md`](RANGKUMAN.md)** — angka hasil ukur, uji, yang belum, cara jalan ulang.

# Web Agen Studio AI v2 (tahap pipeline)

Repo ini berisi dua hal:

1. `web-agen-studio/` — pipeline video frame-by-frame + pipeline suara yang
   sudah jalan dan terverifikasi (tahap P5 & P6 dari SUPER PROMPT v2).
2. Aplikasi Node/Express lama di root repo — tetap seperti sebelumnya.

## Jalankan

```bash
python3 pipeline/video/render.py --model toyota-gr-supra --dur 5  --out out/video/preview.mp4
python3 pipeline/video/render.py --model toyota-gr-supra --dur 30 --out out/video/hero.mp4
python3 tests/check_video.py out/video/hero.mp4 30      # gate T13/T14/T16/T17
python3 pipeline/voice/tts.py "Tenaga 340 PS, dan torsi 500 Nm." --out out/audio/uji.mp3

# Narasi hanya dibuat kalau diminta (tanpa flag = tanpa suara orang)
python3 pipeline/video/render.py --model toyota-gr-supra --dur 8 \
  --out out/video/uji-narasi.mp4 --narasi "Toyota GR Supra melaju di jalan malam."
```

## Struktur

```
data/mobil.json              daftar model + warna + ukuran
pipeline/video/scenes.py     scene 3D: kamera kejar, jalan mengecil ke horizon, kotak 3D
pipeline/video/traffic.py    jadwal menyalip dalam meter (4 kali) + hero sendirian setelah detik 23
pipeline/video/mesh.py       mesh mobil low-poly (bodi melengkung, kaca, pilar, roda)
pipeline/video/caption.py    teks di layar (dibaca dari data/tagline.json)
data/tagline.json            lima kalimat per segmen + tagline penutup
ui/kantor-4-ruang.html       tampilan 4 ruang (naskah, render, periksa, kirim)
ui/index.html                halaman hasil: video, gerbang, bukti frame
scripts/serve_ui.py          server statis + /api/status + /api/jobs (angka dari file)
tests/test_api_status.py     uji bahwa angka UI berasal dari file, bukan HTML
pipeline/video/cars.py       sprite PNG atau mobil prosedural
pipeline/video/postfx.py     vignette, grain, bayangan mobil, fade-to-black
pipeline/video/render.py     render chunked -> ffmpeg stdin, resume per segmen, mux audio
pipeline/voice/normalize.py  angka, rupiah, rentang, desimal, akronim
pipeline/voice/tts.py        edge-tts -> piper -> gTTS -> espeak, cache, validasi
pipeline/voice/validate.py   STT balik (whisper small) + WER
tests/check_video.py         gate video: durasi, codec, gerak, fade, jumlah overtake
```

## Bukti terakhir

- `out/video/hero.mp4`: 30,0 dtk, 1920x1080, h264, audio AAC, 900 frame,
  kamera 3D di belakang mobil (jalan, bangunan, dan mobil lain punya kedalaman).
- `logs/video-check/report.json`: lulus semua (fade akhir gelap, gerak antar frame,
  4 menyalip, hero sendirian setelah 23 dtk).
- `logs/voice-test.json`: 4 dari 5 frasa lulus WER <= 10 persen; frasa yang gagal
  tercatat apa adanya (piper melafalkan "malam" seperti "Malang").
- Narasi opsional terbukti: `out/video/uji-narasi.mp4` (8 dtk). Audio finalnya
  ditranskrip balik dan hasilnya "Toyota GR Supra Melaju di Jalan Malam", WER 0.0.
  Tanpa `--narasi`, video tetap tanpa suara orang.

## Belum dikerjakan

UI 4 ruang (Planner/Builder/QA/Deploy) + 180 fitur (P1-P4, P7, P8). Lihat
`LAPORAN-AKHIR.md`.

## Uji, suara, build, dan deploy

```bash
python3 scripts/env_check.py                 # logs/env-check.txt
python3 tests/run_all.py                     # 12 tahap: video, suara, build, audit, deploy, T01-T21
python3 tests/voice_acceptance.py            # T11 (WER) + T12 (fallback) -> logs/voice-check.md
python3 pipeline/build/build_site.py         # ui/ + media -> dist/
python3 pipeline/qa/audit_site.py --dir dist # skor 0-100 -> logs/qa-report.md
python3 pipeline/deploy/dry_run.py           # pindai rahasia + manifest -> logs/deploy-manifest.json
python3 tests/features_report.py             # status 210 fitur -> logs/features.md
python3 tests/acceptance.py                  # T01-T20 -> logs/acceptance.md
```

Pipeline suara (`pipeline/voice/`): normalisasi teks -> kamus pengucapan ->
SSML -> TTS berantai (edge-tts -> piper -> gTTS -> espeak-ng) -> STT balik
(faster-whisper) -> skor WER. Frasa dengan WER di atas 10% diulang maksimal
tiga kali; kalau tetap gagal, frasa itu dilaporkan gagal.

`pipeline/voice/dict_pron.json` berisi akronim (AI -> A I) dan lafal kata asing
(example -> eksampel, .com -> titik com). Tambahkan entri di sana kalau ada kata
yang salah diucapkan.
