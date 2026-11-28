# RANGKUMAN LENGKAP — Web Agen Studio AI v2

Satu berkas untuk semua: apa yang ada, angka hasil ukur, uji yang lulus, apa yang
belum dan kenapa, cara menjalankan ulang, risiko, dan **koreksi atas klaim saya
sendiri yang ternyata salah** (§8).

Repo `alif121727/ai-agent-engginer`, folder `web-agen-studio/`, branch `main`.
Diperbarui 28-11-2026. Semua angka dibaca dari berkas hasil (`logs/`, `out/`).

---

## 1. Status

Video 30 detik dirender frame-by-frame (bukan slideshow), suara divalidasi STT
balik (5/5 frasa WER 0,0), ada **versi bernarasi** yang terbukti terdengar,
halaman lulus audit 100/100, 20/20 uji terima lulus, dan image Docker-nya sudah
diuji jalan. Yang belum: 129 fitur otonom, model mobil realistis, dan deploy Fly
sungguhan (butuh token).

---

## 2. Angka hasil ukur

### Video

| Berkas | Durasi | Ukuran | RMS audio | Puncak |
|---|---|---|---|---|
| `hero.mp4` (mesin saja) | 30,0 dtk | 23.770.427 B | -18,81 dBFS | -5,78 dB |
| `hero-narasi.mp4` (mesin + narasi) | 30,0 dtk | 23.772.916 B | -17,58 dBFS | -0,53 dB |

Keduanya 1920x1080 · 30 fps · 900 frame · h264 6,14 Mbps · AAC stereo 48 kHz
192 kbps. Gerbang gerak: `lulus: true`, `gagal: []`, gerak antar frame 13,85,
kecerahan akhir 7,8/255, 4 salip, hero sendirian setelah detik 23
(`logs/video-check/report.json`).

### Narasi (`logs/narasi-check.json`)

| Scene | Kalimat | Mesin | WER | Durasi |
|---|---|---|---|---|
| 1 | Mesin menyala, kota masih diam | gtts | 0,0 | 3,02 dtk |
| 2 | Lampu jalan lewat satu per satu | piper | 0,0 | 2,43 dtk |
| 3 | Salip, kembali ke jalur, gas lagi | gtts | 0,0 | 3,53 dtk |
| 4 | Cuma lampu rem yang menemani | gtts | 0,0 | 2,50 dtk |
| 5 | Lalu jalan jadi milik sendiri | gtts | 0,0 | 2,52 dtk |

Bukti benar terdengar: korelasi selubung amplitudo video vs `narasi.wav`
**0,824**; kelima scene naik **+2,5 s/d +3,2 dB** dibanding video tanpa narasi.
Mesin dikecilkan -12 dB saat narasi berbunyi (ducking), narasi -16 dBFS.

### Suara TTS (T11) — `logs/voice-check.md`

| Frasa | Mesin | WER | Terdengar STT |
|---|---|---|---|
| angka | gtts | 0,0 | Video ini berdurasi 30 detik |
| mata-uang `Rp1.240.000` | gtts | 0,0 | satu juta dua ratus empat puluh ribu rupiah |
| akronim `AI, API` | piper | 0,0 | AI dan API bekerja 24 jam |
| campur `example.com, CTA` | gtts | 0,0 | eksempel.com, lalu klik CTA |
| biasa | gtts | 0,0 | uji suara bahasa Indonesia |

Mesin dipilih **berdasarkan WER**, bukan urutan: kalau mesin pertama gagal
validasi, mesin berikut dicoba dan hasil terbaik dipakai. Fallback terbukti
(edge 403 → gtts 15.936 B).

### Halaman — `logs/qa-report.md`

`dist/index.html` **100/100** · `dist/kantor-4-ruang.html` **100/100**
(struktur, aksesibilitas, aset, kinerja masing-masing 100).

---

## 3. Uji terima T01-T20 — `logs/acceptance.md`

| Kode | Hasil | Bukti |
|---|---|---|
| T01 | lulus | semua blok `<script>` lolos `node --check` |
| T02 | lulus | kontras 17,65:1 · 6,31:1 · 16,59:1 |
| T03 | lulus | `sapa()` berubah sesuai tone |
| T04 | lulus | `wait()` berhenti saat dijeda |
| T05 | lulus | kirim ditahan sampai `waitOk && approved` |
| T06 | lulus | panel log + tombol unduh (Blob) |
| T07 | lulus | `data/rencana.json` (5 scene) + `.md` |
| T08 | lulus | `dist/` tanpa rujukan hilang |
| T09 | lulus | audit 100/100 |
| T10 | lulus | dry-run 0 pola rahasia + manifest |
| T11 | lulus | 5/5 frasa WER 0,0 |
| T12 | lulus | edge 403 → mesin lain tetap keluar |
| T13 | lulus | 30,0 dtk · h264 · 1920x1080 · audio ada |
| T14 | lulus | gerak 13,85 · kecerahan akhir 7,8/255 |
| T15 | lulus | meta model `toyota-gr-supra` |
| T16 | lulus | 4 salip |
| T17 | lulus | hero sendirian setelah detik 23 |
| T18 | lulus | tanpa `xfade`/`crossfade`/`Image.blend` |
| T19 | lulus | bunuh proses 1 segmen → lanjutan selesai |
| T20 | lulus | hash video, report, tagline tercatat |

**20 lulus · 0 sebagian · 0 belum.** `python3 tests/run_all.py` → 9 tahap lulus
(tahap narasi ikut dijalankan kalau `out/video/hero-narasi.mp4` ada).

Bug nyata yang ditemukan uji, bukan dari membaca kode:
1. `--no-audio` → `narasi_info` tidak terdefinisi (T19 gagal).
2. Segmen video terpotong dianggap selesai → resume memakai berkas rusak.
3. **edge-tts membuka berkas tujuan sebelum handshake gagal**, sehingga berkas
   hasil mesin sebelumnya tertimpa 0 byte. Sekarang tiap mesin menulis ke
   `.tmp` lalu `os.replace`.
4. Ducking memakai rata-rata bergerak sehingga cuma separuh kedalaman: narasi
   tertimbun mesin (naik cuma 0,5 dB). Diganti deteksi "ada suara 0,35 dtk
   terakhir" → naik 3 dB.

---

## 4. Peta berkas

| Berkas | Fungsi |
|---|---|
| `ui/index.html` | hasil: pemutar video, tabel gerbang, tautan versi bersuara |
| `ui/kantor-4-ruang.html` | UI 4 ruang + log + tone + gerbang + unduh log |
| `pipeline/video/scenes.py` | scene graph L0-L7 (langit, kota neon, jalan, marka, pantulan) |
| `pipeline/video/mesh.py` | bodi melengkung + bayangan |
| `pipeline/video/traffic.py` | lane, jadwal salip, `SOLO_FROM` |
| `pipeline/video/postfx.py` | grade, vignette, grain, fade |
| `pipeline/video/caption.py` | teks layar dari `data/tagline.json` |
| `pipeline/video/render.py` | 900 frame → ffmpeg, segmen atomik, mux audio |
| `pipeline/video/narasi.py` | TTS per scene + ducking + mux → `hero-narasi.mp4` |
| `pipeline/voice/tts.py` | rantai gtts→piper→edge→espeak, pilih yang lolos WER |
| `pipeline/voice/normalize.py` | angka, ribuan, desimal, domain, akronim |
| `pipeline/voice/dict_pron.json` | kamus lafal (28 entri) |
| `pipeline/voice/validate.py` | STT balik + WER (toleran satu huruf) |
| `pipeline/text/llm.py` | naskah dari LLM lokal Qwen2.5-1.5B (tanpa API berbayar) |
| `pipeline/build/build_site.py` | `ui/` + media → `dist/` (alias `kantor.html`) |
| `pipeline/qa/audit_site.py` | skor 0-100 dari pemeriksaan nyata |
| `pipeline/deploy/dry_run.py` | pindai rahasia + manifest hash |
| `tests/acceptance.py` | T01-T20 (+ `--cepat` untuk CI tanpa media) |
| `tests/check_narasi.py` | bukti narasi terdengar (korelasi + RMS per scene) |
| `tests/voice_acceptance.py` | T11/T12 |
| `tests/run_all.py` | 9 tahap berurutan |
| `tests/features_report.py` | `logs/features.md` (210 fitur) |
| `scripts/serve_ui.py` | server statis + `/api/status` |
| `scripts/env_check.py` | `logs/env-check.txt` |
| `Dockerfile` · `fly.toml` · `requirements-web.txt` | image web 643 MB, sudah diuji jalan di port 12001 |
| `.github/workflows/studio.yml` | CI: build, audit, dry-run, T01-T20 cepat |

---

## 5. Fitur 210: 61 selesai · 20 sebagian · 129 belum

Rincian per baris: **`logs/features.md`** (dibuat `tests/features_report.py`).

| Area | Selesai | Sebagian | Belum |
|---|---|---|---|
| Planner | 3 | 1 | 26 |
| Builder | 4 | 2 | 24 |
| QA | 6 | 0 | 24 |
| Deploy/Ops | 3 | 1 | 26 |
| Video | 22 | 5 | 3 |
| Voice | 17 | 7 | 6 |
| UI/UX | 6 | 4 | 20 |

Catatan: prompt menyebut 180 fitur, daftarnya 7 x 30 = 210. Tidak satu pun
ditandai selesai tanpa berkas bukti.

---

## 6. Yang masih belum bisa, dan kenapa

| Hal | Blokir | Bisa jadi kalau |
|---|---|---|
| 129 fitur otonom (Planner/Builder/QA/Deploy) | butuh mesin perencanaan & evaluasi, bukan satu putaran | dikerjakan bertahap |
| Mobil 3D realistis | hanya prosedural low-poly; roda belum berputar | ada aset glTF/Blender |
| Deploy Fly sungguhan | tidak ada `FLY_API_TOKEN` di sesi ini | token diberikan (`fly deploy` sudah siap) |
| Riwayat git 87 MB | `dist/` + model `.onnx` masuk commit `0daeb5e` | izin force push |

---

## 7. Cara menjalankan ulang

```bash
cd web-agen-studio

python3 scripts/env_check.py            # logs/env-check.txt
python3 tests/run_all.py                # 9 tahap
python3 tests/acceptance.py             # T01-T20 (penuh)
python3 tests/acceptance.py --cepat     # tanpa media/model (dipakai CI)
python3 tests/voice_acceptance.py       # T11/T12 -> logs/voice-check.md

python3 pipeline/video/render.py --model toyota-gr-supra --dur 30 \
        --out out/video/hero.mp4 --chunk 120
python3 pipeline/video/narasi.py        # -> out/video/hero-narasi.mp4
python3 tests/check_narasi.py           # -> logs/narasi-check.json

python3 pipeline/text/llm.py --cetak    # naskah dari LLM lokal (opsional)
python3 pipeline/build/build_site.py
python3 pipeline/qa/audit_site.py --dir dist
python3 pipeline/deploy/dry_run.py

python3 scripts/serve_ui.py --dir dist --port 12000
sudo docker build -t studio-uji . && sudo docker run -p 12001:8080 studio-uji
```

Aset besar tidak ikut repo:
- `assets/tts/id_ID-news_tts-medium.onnx` (63 MB) — `huggingface.co/rhasspy/piper-voices`,
  path `id/id_ID/news_tts/medium/` (pakai `news_tts`, bukan `news`).
- `assets/llm/qwen2.5-1.5b-instruct-q4_k_m.gguf` (986 MB) — `bartowski/Qwen2.5-1.5B-Instruct-GGUF`.
Tanpa model TTS, T11 dilaporkan gagal (bukan dilewati diam-diam).

---

## 8. Koreksi: hal yang tadinya saya bilang mustahil

Saya menyebut beberapa hal "tidak bisa" **sebelum benar-benar mengujinya**.
Setelah diuji, empat di antaranya ternyata bisa:

| Klaim saya sebelumnya | Kenyataan setelah diuji |
|---|---|
| "Suara natural tidak bisa, edge-tts 403" | **gTTS jalan** (translate.google.com 200). Sekarang jadi mesin utama; WER 0,0 di 4 dari 5 frasa. |
| "Teks AI tidak bisa, saldo OpenAI 0" | **LLM lokal jalan**: llama-cpp-python + Qwen2.5-1.5B-Instruct (986 MB), menghasilkan 5 baris + tagline, lolos validasi setelah 3 percobaan. Kualitas tulisannya masih di bawah naskah tangan, jadi tidak dipakai untuk video ini. |
| "Deploy belum bisa" | **Image Docker dibangun dan diuji**: 643 MB, `/`, `/hero.mp4`, `/hero-narasi.mp4`, `/kantor.html`, `/api/status` semua 200. `fly.toml` siap; tinggal token. |
| "Narasi berisiko, lebih baik tidak ada" | **Narasi tervalidasi** ditambahkan sebagai berkas terpisah (`hero-narasi.mp4`), dengan bukti korelasi 0,824. |

Yang **tetap** tidak bisa: model mobil realistis (butuh aset), 129 fitur
otonom, token Fly, dan pembersihan riwayat git (butuh izin).

---

## 9. Risiko tersisa

1. **Sandbox reset** menghapus ffmpeg + piper; model TTS/LLM ada di disk tapi
   paket pip harus dipasang ulang. `logs/env-check.txt` menunjukkan kondisi.
2. **gTTS bergantung internet** (translate.google.com). Kalau jaringan berubah,
   rantai otomatis pindah ke piper (offline) dan validasi tetap jalan.
3. **WER toleran satu huruf** — "mesin" vs "masin" dihitung sama. Ini disengaja
   (WER untuk menangkap kata hilang/salah, bukan ejaan), tetapi bukan pengukur
   kualitas audio yang ketat.
4. **Video 24 MB per versi**, belum ada webm/av1.
5. **Belum ada autentikasi** di API; untuk demo, jangan dipublikasikan.
6. **CI** menjalankan uji cepat (tanpa render/STT), jadi T13-T19 belum tercakup
   di CI — hanya saat dijalankan lokal.

---

## 10. Tautan hidup

- Hasil: https://work-1-dqfkjmazfavmzfjk.prod-runtime.all-hands.dev/
- Versi bernarasi: …/hero-narasi.mp4
- UI 4 ruang: …/kantor.html
- Kontainer (port 12001): https://work-2-dqfkjmazfavmzfjk.prod-runtime.all-hands.dev/
- Berkas ini: …/RANGKUMAN.md

---

## 11. Langkah berikutnya

1. Isi `FLY_API_TOKEN` → `fly deploy` (berkas sudah siap, image sudah terbukti).
2. Tulis ulang riwayat git supaya 87 MB hilang (butuh izin).
3. Roda berputar + mesh lebih halus (murni kode, tidak terhalang).
4. Fitur QA: Lighthouse, link checker, uji 404.
5. Naskah LLM lokal: naikkan ke Qwen2.5-7B (RAM 15 GB cukup) untuk kualitas
   tulisan yang layak dipakai, lalu bandingkan dengan naskah tangan.
