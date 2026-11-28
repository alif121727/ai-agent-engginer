# RANGKUMAN LENGKAP — Web Agen Studio AI v2

Satu berkas untuk semua: apa yang ada, angka hasil ukur, uji yang lulus, apa yang
belum dan kenapa, cara menjalankan ulang, dan risiko. Semua angka di bawah
dibaca dari berkas hasil (`logs/`, `out/`), bukan perkiraan.

Repo: `alif121727/ai-agent-engginer`, folder `web-agen-studio/`, branch `main`.
Terakhir diperbarui: 27-11-2026 · Python 3.13.15 · 3.571 baris kode pipeline+uji.

---

## 1. Status satu baris

Video 30 detik benar-benar dirender frame-by-frame (bukan slideshow), suara
divalidasi balik dengan STT (5/5 frasa WER <= 10%), halaman lulus audit
100/100, dan 20/20 uji terima lulus — tetapi hanya 61 dari 210 fitur yang
selesai. Sisanya butuh mesin otonom, saldo API, atau aset 3D yang tidak ada.

---

## 2. Angka hasil ukur terakhir

### Video — `out/video/hero.mp4`

| Ukuran | Nilai | Sumber |
|---|---|---|
| Durasi | 30,0 detik (900 frame @ 30 fps) | `logs/video-check/report.json` |
| Resolusi / codec | 1920x1080 / h264 yuv420p | sama |
| Bitrate video / total | 6,14 / 6,34 Mbps | `ffprobe` |
| Audio | AAC stereo 48 kHz 192 kbps | sama |
| Ukuran berkas | 23.770.427 B (23,8 MB) | sama |
| Kecerahan awal / tengah / akhir | 39,2 / 38,4 / **7,8** dari 255 | sama |
| Gerak antar frame (10,0 vs 10,1 dtk) | **13,85** | sama |
| Jumlah salip terdeteksi | **4** | sama |
| Hero sendirian setelah detik 23 | **ya** | sama |
| Gerbang | `lulus: true`, `gagal: []` | sama |

### Audio video (diukur ulang dari mp4 final)

| Ukuran | Nilai |
|---|---|
| RMS | **-18,81 dBFS** |
| Puncak | -5,78 dB (0,514 linear) |
| Korelasi L/R | 0,87 (bukan mono) |
| Sebaran energi | 62,5% di 80-200 Hz (mesin), 11,7% 1,2-6 kHz (ban/angin) |

Isi suara: mesin 5 gigi dari kurva kecepatan gambar, desis ban kiri/kanan dari
derau berbeda, angin, dengung kota, whoosh tiap mobil yang disalip (digeser
kiri/kanan sesuai lane), tiga pantulan ruang 31/47/73 ms.

### Suara narasi (TTS) — `logs/voice-check.md`

| Frasa | Engine | WER | Yang didengar STT |
|---|---|---|---|
| angka | piper | 0,0 | Video ini berdurasi 30 detik |
| mata-uang `Rp1.240.000` | piper | 0,0 | satu juta dua ratus empat puluh ribu rupiah |
| akronim `AI, API` | piper | 0,0 | A I dan A P I bekerja 24 jam |
| campur `example.com, CTA` | piper | **0,1** | eksampel titik com, lalu klik CTA |
| biasa | piper | 0,0 | uji suara bahasa Indonesia |

Fallback: diminta `edge` → gagal 403 → `piper` keluar 13.484 B. **Lulus.**

### Halaman — `logs/qa-report.md`

| Halaman | Struktur | Aksesibilitas | Aset | Kinerja | Total |
|---|---|---|---|---|---|
| `dist/index.html` | 100 | 100 | 100 | 100 | **100/100** |
| `dist/kantor-4-ruang.html` | 100 | 100 | 100 | 100 | **100/100** |

---

## 3. Uji terima T01-T20 — `logs/acceptance.md`

| Kode | Hasil | Bukti ringkas |
|---|---|---|
| T01 | lulus | semua blok `<script>` lolos `node --check` |
| T02 | lulus | kontras 17,65:1 · 6,31:1 · 16,59:1 |
| T03 | lulus | `sapa()` berubah: "kamu memilih mobil ini" vs "Anda memilih mobil ini" |
| T04 | lulus | `paused=!paused`, `wait()` berhenti saat dijeda |
| T05 | lulus | kirim ditahan sampai `waitOk && approved` |
| T06 | lulus | panel log 5 baris + tombol unduh (Blob) |
| T07 | lulus | `data/rencana.json` (5 scene) + `data/rencana.md` |
| T08 | lulus | `dist/` 23.538 KB, tanpa rujukan hilang |
| T09 | lulus | audit 100/100 dua halaman |
| T10 | lulus | dry-run 10 berkas 24,1 MB, 0 pola rahasia |
| T11 | lulus | 5/5 frasa WER <= 10% |
| T12 | lulus | edge 403 → piper tetap keluar |
| T13 | lulus | 30,0 dtk · h264 · 1920x1080 · audio ada |
| T14 | lulus | gerak 13,85 · kecerahan akhir 7,8/255 |
| T15 | lulus | meta model `toyota-gr-supra` |
| T16 | lulus | 4 salip |
| T17 | lulus | hero sendirian setelah detik 23 |
| T18 | lulus | tidak ada `xfade`/`crossfade`/`Image.blend` |
| T19 | lulus | proses dibunuh setelah 1 segmen → lanjutan selesai |
| T20 | lulus | hash video, report, tagline tercatat |

**20 lulus · 0 sebagian · 0 belum.** Hasil: `python3 tests/run_all.py` →
"Selesai: 8/8 tahap lulus".

Dua bug produksi ditemukan justru oleh uji ini (bukan dari membaca kode):
`--no-audio` membuat `narasi_info` tidak terdefinisi (T19 gagal), dan segmen
video terpotong dianggap selesai sehingga resume memakai berkas rusak.

---

## 4. Peta berkas

| Berkas | Fungsi |
|---|---|
| `ui/index.html` | halaman hasil: pemutar video, tabel gerbang, bukti frame |
| `ui/kantor-4-ruang.html` | UI 4 ruang (naskah/render/periksa/kirim), log, tone, gerbang persetujuan, unduh log |
| `pipeline/video/scenes.py` | scene graph L0-L7: langit 3 lapis, kota + neon, jalan, marka, pantulan aspal |
| `pipeline/video/mesh.py` | bodi mobil melengkung (profil `_half_width`) + bayangan |
| `pipeline/video/traffic.py` | lane, spawn, jadwal salip, `SOLO_FROM` |
| `pipeline/video/postfx.py` | grade (teal/warm), vignette, grain, fade |
| `pipeline/video/caption.py` | teks layar dari `data/tagline.json` |
| `pipeline/video/render.py` | 900 frame → ffmpeg stdin, segmen `.parts` tulis atomik, audio mux |
| `pipeline/voice/normalize.py` | angka, ribuan, desimal, domain, akronim, tone formal |
| `pipeline/voice/dict_pron.json` | kamus lafal (26 entri: AI→A I, example→eksampel) |
| `pipeline/voice/ssml.py` | builder SSML (dipakai edge-tts) |
| `pipeline/voice/tts.py` | rantai edge→piper→gTTS→espeak, cache hash, potong kalimat panjang |
| `pipeline/voice/validate.py` | STT balik (faster-whisper) + skor WER |
| `pipeline/build/build_site.py` | `ui/` + media → `dist/` (termasuk alias `kantor.html`) |
| `pipeline/qa/audit_site.py` | skor 0-100 per kategori dari pemeriksaan nyata |
| `pipeline/deploy/dry_run.py` | pindai 6 pola rahasia + manifest hash |
| `tests/acceptance.py` | T01-T20 |
| `tests/voice_acceptance.py` | T11/T12 |
| `tests/features_report.py` | menghasilkan `logs/features.md` (210 fitur) |
| `tests/run_all.py` | 8 tahap berurutan |
| `scripts/serve_ui.py` | server statis + `/api/status` + `/api/jobs` |
| `scripts/env_check.py` | `logs/env-check.txt` |
| `data/mobil.json` | daftar model (default `toyota-gr-supra`) |
| `data/tagline.json` · `data/rencana.json|md` | naskah + rencana |
| `LAPORAN-AKHIR.md` | laporan 7 bagian (format super prompt §9) |

---

## 5. Fitur 210: 61 selesai · 20 sebagian · 129 belum

Rincian per baris ada di **`logs/features.md`** (dibuat ulang oleh
`tests/features_report.py`, bukan ditulis tangan).

| Area | Selesai | Sebagian | Belum |
|---|---|---|---|
| Planner | 3 | 1 | 26 |
| Builder | 4 | 2 | 24 |
| QA | 6 | 0 | 24 |
| Deploy/Ops | 3 | 1 | 26 |
| Video | 22 | 5 | 3 |
| Voice | 17 | 7 | 6 |
| UI/UX | 6 | 4 | 20 |

Super prompt menyebut "180 fitur", tetapi daftar §4.1-§4.7 berisi 7 area x 30 =
210. Yang dihitung 210.

**Tidak satu pun** ditandai selesai tanpa berkas bukti.

---

## 6. Yang tidak bisa dikerjakan di sini, dan kenapa

| Hal | Blokir | Bisa jadi kalau |
|---|---|---|
| 129 fitur (Planner/Builder/QA/Deploy) | butuh mesin otonom per area, bukan satu putaran | dikerjakan bertahap per area |
| Teks dibuat AI | kunci OpenAI valid tapi saldo **0** → `429 insufficient_quota`; DeepSeek juga 0 | saldo diisi |
| Suara natural (edge-tts) | `speech.platform.bing.com` **403** dari sandbox | jaringan lain / TTS berbayar |
| Mobil 3D realistis | hanya prosedural low-poly; **roda tidak berputar**, bodi dari pita datar | ada aset glTF/Blender |
| Deploy Fly | belum ada token/akun | `FLY_API_TOKEN` diberikan |
| Riwayat git 87 MB | `dist/` (24 MB) + model `.onnx` (63 MB) sudah masuk commit `0daeb5e` | izin force push untuk tulis ulang riwayat |
| CI otomatis | belum ada `.github/workflows` | saya bisa tambahkan (tidak terhalang) |

Catatan: tiga blokir pertama (saldo API, blokir jaringan, aset 3D) akan
menghadang AI mana pun di sandbox ini.

---

## 7. Cara menjalankan ulang

```bash
cd web-agen-studio

# 0. lingkungan -> logs/env-check.txt
python3 scripts/env_check.py

# 1. semua uji -> akhir "8/8 tahap lulus"
python3 tests/run_all.py

# 2. suara saja -> logs/voice-check.md
pip install -r requirements.txt
python3 tests/voice_acceptance.py

# 3. render video 30 dtk (900 frame, ~9,5 menit, ~610 ms/frame)
python3 pipeline/video/render.py --model toyota-gr-supra --dur 30 \
        --out out/video/hero.mp4 --chunk 120
python3 tests/check_video.py              # -> logs/video-check/report.json

# 4. bangun + audit + kemas
python3 pipeline/build/build_site.py      # ui/ + media -> dist/
python3 pipeline/qa/audit_site.py --dir dist
python3 pipeline/deploy/dry_run.py

# 5. sajikan
python3 scripts/serve_ui.py --dir dist --port 12000
```

Model piper (`id_ID-news_tts-medium.onnx`, 63 MB) **tidak ikut repo** dan
diabaikan git. Unduh `id_ID-news_tts-medium.onnx` + `.json` dari
`huggingface.co/rhasspy/piper-voices/resolve/main/id/id_ID/news_tts/medium/`
(perhatikan `news_tts`, bukan `news`) ke `assets/tts/`. Tanpa model itu T11
gagal — dan dilaporkan gagal, bukan dilewati.

---

## 8. Catatan lingkungan yang mahal dipelajari

1. **Sandbox reset** menghapus ffmpeg dan piper. Biner ffmpeg ada di
   `/workspace/tools/bin/`; piper dipasang ulang `pip install piper-tts`.
   `logs/env-check.txt` menunjukkan kondisi sebenarnya.
2. **faster-whisper 1.2.1 + PyAV baru bentrok** (`av.open(metadata_errors=…)`
   TypeError). Jalan keluar: dekode lewat ffmpeg ke f32le 16 kHz, kirim ndarray
   ke `model.transcribe()` — PyAV tidak dipakai.
3. **Normalisasi**: pemisah ribuan harus diproses sebelum aturan desimal, kalau
   tidak `1.240.000` jadi "satu koma dua ratus empat puluh".
4. **Piper** tidak berhenti di kalimat panjang; pecah di ", lalu"/"kemudian"
   bila teks > 70 karakter, kalau tidak STT menangkap "comlalu".
5. **`git add -A`** pernah memasukkan `dist/` dan model 63 MB. Sekarang
   `.gitignore` sudah memuat keduanya, tetapi blob lama masih di riwayat.
6. **Pagar pembatas 3D**: lewati segmen < 6,5 m dari kamera, kalau tidak jadi
   dinding raksasa di tepi layar.
7. **Grade** butuh clamp luma 0..1 sebelum pangkat pecahan, kalau tidak NaN →
   frame hitam.

---

## 9. Keputusan desain (dan alasannya)

1. **Engine 3D dipertahankan, bukan diganti renderer 2D dari §11.4.**
   Starter 2D itu memindahkan sprite mobil secara horizontal; repo ini sudah
   punya scene graph 3D nyata yang lolos §5 dan R8. Menggantinya = regresi.
2. **Piper, bukan edge-tts.** Edge diblokir 403. Piper offline, model 63 MB,
   dan satu-satunya yang terbukti lulus WER di sini.
3. **Teks layar ditulis tangan di `data/tagline.json`.** Karena saldo API 0,
   bukan karena malas. Kalau berkas itu dihapus, video tetap dirender tanpa teks
   (tidak mengarang).
4. **Tidak ada narasi suara di video.** Permintaan awal: jangan ada suara
   sintetis yang salah. Narasi hanya dibuat kalau diminta eksplisit.

---

## 10. Tautan hidup (semua 200, sudah diuji di peramban)

- Hasil: https://work-1-dqfkjmazfavmzfjk.prod-runtime.all-hands.dev/
- Video: https://work-1-dqfkjmazfavmzfjk.prod-runtime.all-hands.dev/hero.mp4
- UI 4 ruang: https://work-1-dqfkjmazfavmzfjk.prod-runtime.all-hands.dev/kantor.html
- Status API: https://work-1-dqfkjmazfavmzfjk.prod-runtime.all-hands.dev/api/status

---

## 11. Langkah berikutnya, berurutan menurut manfaat

1. **CI GitHub Actions** yang menjalankan `tests/run_all.py` — menangkap
   regresi seperti bug T19. Tidak terhalang apa pun.
2. **Bersihkan riwayat git** (butuh izin force push) → klon turun dari ~87 MB.
3. **Normalisasi LUFS -16 untuk narasi** (butuh ffmpeg loudnorm, sudah ada).
4. **Roda berputar + mesh lebih halus** di `mesh.py`.
5. **Fitur QA** (Lighthouse, link checker, uji 404) — dampaknya langsung
   terlihat di skor.
6. **Planner/Builder otonom** — baru masuk akal kalau saldo API sudah diisi.
7. **Deploy Fly** — setelah token tersedia.
