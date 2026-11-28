# LAPORAN AKHIR — Web Agen Studio AI v2

Terakhir diperbarui: 27-11-2026. Semua angka di bawah berasal dari berkas yang
bisa dibuka ulang, bukan dari perkiraan. Perintah untuk mengulang ada di §6.

---

## 1. Status per phase

| Phase | Isi | Status | Bukti |
|---|---|---|---|
| P0 | Cek lingkungan + baca referensi | **lulus** | `logs/env-check.txt`; `../Kantor Agent IG.html` dibaca untuk token & tata letak |
| P1 | Kerangka UI 4 ruang + panel + log + tone + gerbang | **lulus** | `ui/kantor-4-ruang.html`; T01, T03-T06 lulus |
| P2 | 30 fitur UI/UX | **sebagian** | 9 selesai, 5 sebagian, 16 belum — `logs/features.md` |
| P3 | Planner + Builder + QA satu putaran | **sebagian** | Planner `data/rencana.json|md`; Builder `dist/` (T08); QA `logs/qa-report.md` 100/100 (T09) |
| P4 | Deploy/Ops | **sebagian** | dry-run + pindai rahasia + manifest (T10); rollback, purge, riwayat deploy belum |
| P5 | Pipeline suara §6 | **lulus** | T11 5/5 frasa WER <= 10%, T12 fallback terbukti |
| P6 | Pipeline video §5 | **lulus** | T13-T19 lulus, `logs/video-check/report.json` |
| P7 | Integrasi penuh satu siklus | **sebagian** | tahap saling menyambung lewat `tests/run_all.py`; belum satu perintah naskah→render→periksa→kirim |
| P8 | Uji akhir + laporan | **lulus** | `logs/acceptance.md`: 20 lulus · 0 sebagian · 0 belum |

---

## 2. Fitur per area

Rincian 210 baris (7 area x 30) ada di **`logs/features.md`**.

| Area | Selesai | Sebagian | Belum |
|---|---|---|---|
| Planner | 3 | 1 | 26 |
| Builder | 4 | 2 | 24 |
| QA | 6 | 0 | 24 |
| Deploy/Ops | 3 | 1 | 26 |
| Video | 22 | 5 | 3 |
| Voice | 17 | 7 | 6 |
| UI/UX | 6 | 4 | 20 |
| **Total** | **61** | **20** | **129** |

Catatan kejujuran: super prompt menyebut "180 fitur", tetapi daftar §4.1-§4.7
berisi 7 area x 30 = 210. Yang dihitung 210.

129 fitur belum dikerjakan dan tidak diklaim. Sebagian besar ada di Planner,
Builder, QA, dan Deploy — area yang butuh mesin otonom (parser brief, task graph,
Lighthouse, rollback) dan tidak selesai dalam satu putaran bersama video/suara.

---

## 3. Uji terima T01-T20

Sumber: `logs/acceptance.md`, dihasilkan `tests/acceptance.py`.

| Kode | Hasil | Bukti ringkas |
|---|---|---|
| T01 | lulus | semua blok `<script>` lolos `node --check` |
| T02 | lulus | kontras 17,65:1 · 6,31:1 · 16,59:1 |
| T03 | lulus | `sapa()` berubah: "kamu memilih mobil ini" vs "Anda memilih mobil ini" |
| T04 | lulus | `paused=!paused`, `wait()` berhenti saat dijeda |
| T05 | lulus | kirim ditahan sampai `waitOk && approved` |
| T06 | lulus | panel log 5 baris + tombol unduh (Blob) |
| T07 | lulus | `data/rencana.json` (5 scene) + `data/rencana.md` |
| T08 | lulus | `dist/` 23.555 KB, tanpa rujukan hilang |
| T09 | lulus | `dist/index.html` 100/100, `dist/kantor-4-ruang.html` 100/100 |
| T10 | lulus | dry-run 10 berkas 24,1 MB, 0 pola rahasia |
| T11 | lulus | 5/5 frasa WER <= 10% (tertinggi 0,1) |
| T12 | lulus | edge-tts 403 → piper tetap keluar 13.484 B |
| T13 | lulus | 30,0 dtk · h264 · 1920x1080 · audio ada |
| T14 | lulus | gerak antar frame 13,85 · kecerahan akhir 7,8/255 |
| T15 | lulus | meta model `toyota-gr-supra` (Toyota GR Supra) |
| T16 | lulus | 4 salip |
| T17 | lulus | hero sendirian setelah detik 23 |
| T18 | lulus | tidak ada `xfade`/`crossfade`/`Image.blend` di kode render |
| T19 | lulus | proses dibunuh setelah 1 segmen, lanjutan selesai (tulis atomik) |
| T20 | lulus | hash dicatat: video, report, tagline |

Dua bug ditemukan karena uji ini, bukan karena membaca kode:
`--no-audio` membuat `narasi_info` tidak terdefinisi (T19 gagal), dan segmen
video terpotong dianggap selesai sehingga resume memakai berkas rusak.

Rincian per frasa suara: `logs/voice-check.md`.

---

## 4. Berkas keluaran

Artefak publik (`dist/`, dari `logs/deploy-manifest.json`):

| Berkas | Ukuran | SHA1 (16) |
|---|---|---|
| `hero.mp4` | 23.770.427 B | `5042ef144994ad65` |
| `index.html` | 5.415 B | `dc44efadca096db2` |
| `kantor-4-ruang.html` | 18.007 B | `e348a353ed245d3f` |
| `kantor.html` (salinan) | 18.007 B | `e348a353ed245d3f` |
| `detik-4.jpg` | 75.001 B | `18a8fc51f905db7d` |
| `detik-10.jpg` | 80.028 B | `3d9c4e563937041e` |
| `detik-16.jpg` | 71.149 B | `84d88cd2928710c3` |
| `hero-sendirian.jpg` | 81.891 B | `13e4bcca545e944c` |
| `report-video.json` | 317 B | `69dcb9ba214d71a2` |
| `tagline.json` | 568 B | `44d9cafc56fd503d` |

Keluaran uji: `out/video/hero.mp4` (+`.meta.json`), `out/audio/voice-check/*.mp3`,
`logs/{env-check.txt, video-check/, qa-report.md|json, acceptance.md|json,
features.md, voice-check.md|json, deploy-manifest.json}`.

---

## 5. Yang belum ada — alasan dan rekomendasi

1. **129 fitur (§2).** Butuh mesin otonom per area. Rekomendasi: kerjakan QA
   lebih dulu (Lighthouse + link checker) karena hasilnya langsung terlihat.
2. **edge-tts diblokir 403** di jaringan ini; suara memakai piper.
   Rekomendasi: jalankan di jaringan yang mengizinkan
   `speech.platform.bing.com`, atau pakai TTS berbayar.
3. **Normalisasi LUFS -16, de-esser, noise gate, trim silence** belum diterapkan
   ke klip narasi. Audio video sudah ditarget -16 dBFS RMS, narasi belum.
4. **Video satu lingkungan** (kota malam). Pilihan waktu/cuaca/lingkungan belum
   ada; yang ada variasi warna kota.
5. **Roda tidak berputar**, bodi masih pita datar (belum NURBS).
6. **Planner/Builder/Deploy belum otonom**; tombol "Setujui & kirim" simulasi.
7. **Deploy Fly** belum dijalankan. Target aktif: server statis lokal port 12000.

---

## 6. Cara menjalankan ulang

```bash
cd web-agen-studio

# 0. lingkungan
python3 scripts/env_check.py                 # -> logs/env-check.txt

# 1. seluruh uji (video, suara, build, audit, deploy dry-run, T01-T20)
python3 tests/run_all.py                     # akhir: "8/8 tahap lulus"

# 2. suara saja (model piper diunduh sekali)
pip install -r requirements.txt
python3 tests/voice_acceptance.py            # -> logs/voice-check.md

# 3. render video 30 dtk (900 frame, ~9,5 menit)
python3 pipeline/video/render.py --model toyota-gr-supra --dur 30 \
        --out out/video/hero.mp4 --chunk 120
python3 tests/check_video.py                 # -> logs/video-check/report.json

# 4. bangun + audit + kemas
python3 pipeline/build/build_site.py         # ui/ + media -> dist/
python3 pipeline/qa/audit_site.py --dir dist # -> logs/qa-report.md
python3 pipeline/deploy/dry_run.py           # -> logs/deploy-manifest.json

# 5. sajikan
python3 scripts/serve_ui.py --dir dist --port 12000
```

Model piper (63 MB) tidak ikut repo: unduh `id_ID-news_tts-medium.onnx` + `.json`
dari `huggingface.co/rhasspy/piper-voices` ke `assets/tts/`. Tanpa model itu T11
gagal — dan dilaporkan gagal, bukan dilewati.

---

## 7. Risiko tersisa

1. **Sandbox reset.** ffmpeg dan piper hilang setelah container restart.
   Biner ffmpeg ada di `/workspace/tools/bin/`; piper dipasang ulang dengan
   `pip install piper-tts`.
2. **Model Whisper** diunduh saat pertama dipakai; tanpa jaringan T11 berhenti
   dengan `tersedia: False` (bukan lulus palsu).
3. **WER 0,1 pada frasa URL** tepat di ambang. Frasa lain 0,0. Kalau ambang
   diturunkan ke 5%, frasa itu gagal; perbaiki pelafalan "titik".
4. **Video 24 MB untuk 30 detik**, belum ada webm/av1.
5. **Belum ada autentikasi.** `/api/status` dan `/api/jobs` terbuka; untuk demo
   lokal saja.
6. **Tidak ada CI.** Semua uji manual. Menempelkan `tests/run_all.py` ke GitHub
   Actions akan menangkap regresi seperti bug T19.
