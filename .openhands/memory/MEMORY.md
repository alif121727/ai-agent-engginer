# Project memory — AI Studio Otomotif

Repo `alif121727/ai-agent-engginer`, branch `main`. Brief otomotif -> `.mp4`
lewat 9 agen dengan meja kerja tetap. Node + `--experimental-strip-types` (server
tanpa build), Express 5, SQLite, esbuild untuk UI. Semua teks UI Bahasa Indonesia.
Detail panjang ada di `archive/MEMORY-full-2026-11-20.md` dan log harian.

## Invarian yang mudah dilanggar
- **Minimum 30 dtk** per video, dijaga `src/core/brief.ts`.
- **Tidak boleh mengarang spesifikasi**; visual hanya dari berkas nyata.
- **Tiap agen hanya menulis artefaknya sendiri** (`config/agents.json`
  `artifacts.writes`, ditegakkan `guardArtifactWrite`). Nama stage != nama
  artefak (`aset-visual` menulis `assets.json`).
- **QA adalah gerbang nyata**: tulis `qa.json` dulu, baru `PermanentError` bila
  gagal. Stage QA `done` wajib punya `qa.json`.
- **Rewind harus menghapus checkpoint** berkunci *nama stage*, kalau tidak daftar
  `done` per scene bertahan dan aset tidak pernah dibuat ulang.
- **Jangan menaruh `referenceImage` yang sudah ada di daftar kandidat**
  (`localCandidateOrder()` di `src/visuals/adapters.ts`) — rotasi foto bergeser
  satu dan QA menolak "scene terlalu mirip".

## Jebakan lingkungan (mahal dipelajari)
- **Versi ffmpeg menentukan, bukan logika.** Debian = 5.1, host = 9.0.
  `loudnorm,aresample=48000` tanpa `aformat=...:channel_layouts=stereo` gagal
  di 5.1 dan `muxAudio` mengembalikan `false` diam-diam -> video tanpa audio.
  Uji perubahan audio di Docker, jangan hanya `npm test`.
- **Jangan pernah memberi `-ss` untuk gambar diam** — 0 frame, semua metrik
  jadi 0 dan semua foto dinilai blur. Dijaga `seekArgs()` di `src/render/ffmpeg.ts`.
- Ketajaman harus pada **480x270**. Kalibrasi: foto asli 18-26, blur sigma-6 ~2,
  placeholder rata = 0. `minSharpness` 8 (`config/defaults.json`).
- Worker meng-cache modul; **restart `src/worker/main.ts`** setelah mengubah
  agen/render.
- API menyajikan `public/` dengan `?v=` ber-hash. Setelah `build:ui`, hard-reload
  atau tambah query, kalau tidak browser memakai JS lama.
- Sandbox reset menghapus ffmpeg/piper. Binari di `/workspace/tools/bin`
  (ffmpeg + ffprobe). `src/core/env.ts` memperbaiki PATH dan di-import api,
  worker, dan `tests/run.ts`.
- Docker butuh `piper-tts` di `/opt/piper` + model `assets/tts/*.onnx`
  (gitignored), diunduh **setelah** `COPY . .`. Uji image dengan
  `-e WORKER_IN_PROCESS=1`, kalau tidak job menggantung `queued`.

## Dua build UI (sering tertukar)
- `build:studio` = **kanonik** -> `netlify-site/` + salinan ke `public/assets/`.
- `build:ui` = legacy (`public/app.js`), kini keluar lebih awal bila
  `public/assets/studio.js` ada.
- Ubah hash URL saja tidak memuat ulang bundel; uji dengan `?cb=1`.

## Deploy
- **Kanonik: GitHub Pages** https://alif121727.github.io/ai-agent-engginer/ .
  Push `main` -> `.github/workflows/pages.yml` build lalu `git push -f` ke
  `gh-pages` (mode **legacy**). Jangan pakai `actions/deploy-pages`.
- **Netlify** https://agent-studio-ai.netlify.app — build dari Git SELALU gagal
  (kredit akun habis, `skipped=true`), jadi push tidak memperbarui situs. Jalur
  yang jalan: `scripts/deploy-netlify.sh` (deploy preview tanpa kredit -> restore
  ke produksi).
- Verifikasi deploy selalu dengan `?cb=$(date +%s)`; CDN menyajikan HTML lama
  beberapa menit.
- Netlify mengabaikan override `Content-Type`, jadi manifest disajikan sebagai
  `manifest.json`.

## Akun & API
- Admin seed `admin@studio.id`; login menerima **username atau email** di field
  yang sama (`users.username`). **`POST /api/login` field-nya `email`**, bukan
  `account`/`identifier`. `/api/auth/login` bukan rute (itu middleware 401).
- Password tidak disimpan di repo. Reset:
  `node --experimental-strip-types scripts/reset-password.ts <email|username> <password> [new-username]`.
  `db().run()` mengembalikan void — cek dengan `db().get()`, jangan `result.changes`.
- Buat job: `POST /api/jobs` `{brief:{model,tagline,durasi,rasio,keunggulan}}`
  (butuh cookie). Unduh: `GET /api/jobs/:id/file/video.mp4`. Media
  `/api/jobs/:id/file/*` butuh `?token=`.

## Data & aset
- `assets/own/<slug>/` dirender **apa adanya**; QA hanya mengukur ketajaman, jadi
  foto stok lolos dan menghasilkan video tanpa mobil. Cek dengan
  `strings foto-1.jpg | head -1` (muncul `Picsum ID:` untuk unduhan stok).
- `.gitignore` sengaja meng-*un-ignore* `jobs/*/artifacts/**`; `git add -A`
  menyeret artefak job baru. Stage eksplisit kalau hanya ingin kode.
- `video/` + `thumb/` di `netlify-site/` **di-track** (~35 MB) karena build
  Netlify jalan dari checkout bersih.

## Audio & narasi
- Piper lokal (gratis) atau ElevenLabs. Pakai `ttsAvailable()`, jangan
  `Boolean(process.env.TTS_API_KEY)`.
- Narasi benar-benar ada: RMS per scene ~-18 dB, atau korelasi selubung audio
  `video.mp4` vs `narration.wav` = 0,879.
- Jitter f0 diukur dengan jendela 1024 @ 8 kHz. Drone 0-2%, mesin asli 57-227%.
- Perbaiki audio terbit dengan **remux** (`-c:v copy`), bukan render ulang.
- Kunci LLM user = DeepSeek (`api.deepseek.com/v1`), saldo 0 -> HTTP 402.
  Bedakan 402 "saldo habis" vs 401/403 "kunci ditolak".

## Car-chase renderer (`/workspace/car-chase/`, terpisah dari app studio)
- Renderer numpy/OpenCV offline, **bukan** bagian app Express. `bash make.sh`
  -> `out/car-chase-60s.mp4` (~14 menit, ~0,56 dtk/frame).
- **Akar faceting**: `car_items` menggambar tiap quad flat + painter's algorithm.
  Diperbaiki: normal per-vertex di `CarModel.VN` + rasterisasi segitiga ke
  **z-buffer** bersama (`_fill_tri`). Rasio faset 0,862 -> 0,466.
- **Jebakan ruang warna**: `sky_sample` mengembalikan sRGB 0-255, penjumlahan
  cahaya linear 0-1. Harus `(sky/255)**2.2`, kalau tidak mobil jadi putih total.
- Dimensi harus dicek dari **bbox**, bukan dict spec: roda keluar fender,
  endplate sayap, splitter, dan lengkung roda di bawah y=0 semuanya
  membengkakkan bbox. Pakai `clip_ground=True`, roda di dalam lebar fender.
- Metrik faset butuh render terisolasi (latar abu + mask z-buffer); mask
  kecerahan `g<60` ikut menangkap aspal dan angkanya tak berarti.

## Perpustakaan: tiga status, bukan dua
- `rendered.ts` `qa` sekarang `'lolos' | 'tanpa-foto' | 'render-3d'`.
  `render-3d` = dirender dari geometri 3D prosedural (car-chase), tanpa foto
  maupun gambar AI. Jangan pernah melabelinya "FOTO ASLI".
- Entri `render-3d` **tidak boleh** jadi proyek benih (`seedFrom` melewatinya):
  video itu dibuat di luar pipeline, jadi tidak punya tahap/artefak/QA.
  Membuatkannya proyek = mengarang riwayat kerja.
- Tes "jumlah benih = video ber-katalog" harus memakai filter yang sama
  (`catalogSlug && qa !== 'render-3d'`), kalau tidak tes gagal saat menambah
  entri render-3d.
- Video baru wajib ada di **dua** tempat: `netlify-site/video/<slug>.mp4` dan
  `netlify-site/thumb/<slug>.jpg` (di-track git; Pages membangun dari
  checkout bersih). Thumbnail: pilih frame dengan `ffprobe -f lavfi
  movie=...:seek_point=<t>,signalstats` -> YAVG tertinggi, jangan menebak dari
  ukuran berkas.

## Catatan kerja
- Saya tidak bisa melihat gambar di lingkungan ini. Verifikasi visual dengan
  metrik numerik (ffprobe, statistik piksel, korelasi), bukan tangkapan layar.
- `npm test` = 183 pemeriksaan, keluar non-zero bila gagal.

## Template mobil (cartpl) di studio
- `templates/cars/` + `templates/schema/v1.json` mendeskripsikan mobil; `cartpl/`
  (Python) satu-satunya validator/renderer. `src/core/car-templates.ts` hanya
  membaca JSON untuk UI dan mengikuti rantai `meta.extends` sendiri.
- `GET /api/car-templates` didaftarkan **sebelum** `app.use('/api', requireAuth)`
  supaya Garasi bisa menampilkannya tanpa login. Pindahkan ke bawah middleware
  itu dan panel hilang tanpa galat.
- Pratinjau: `python3 -m cartpl render-preview --all -o public/cartpl-preview --size 512`.
- Body default `_base.json` = `[0.02,0.02,0.025]` (hampir hitam) — frame hero
  gelap itu warna spec, bukan bug.
- Uji visibilitas hero: warnai `body_base` merah terang lalu hitung piksel merah
  (15.5% frame, bbox rasio 2.53 = siluet mobil). Diff antar-model saja tidak
  membuktikan apa pun karena latar juga bergeser.

## car-chase (pipeline render Python, di /workspace/car-chase)
- Repo git terpisah, belum ada remote. Deps yang wajib: numpy, opencv-python-headless,
  scipy; untuk test cartpl juga pytest, jsonschema, pillow.
- **ffmpeg tidak terpasang di image ini.** `apt-get` gagal (bukan root). Pakai
  `pip install imageio-ffmpeg` lalu symlink binernya ke `~/.local/bin/ffmpeg`
  dan tambahkan dir itu ke PATH; render_all.py memanggil `ffmpeg` dari PATH.
- `car_selected.json` adalah **snapshot spec**, bukan referensi hidup. Setelah
  mengubah `project/cartpl/builder.py` atau `templates/`, WAJIB regenerasi:
  `cd project && PYTHONPATH=. python3 -m cartpl select mid-engine-supercar \
   --out /workspace/car-chase/car_selected.json --force`.
  Kalau tidak, `render.py` menangkap exception lalu diam-diam kembali ke model
  bawaan `cars.py` (muncul baris `[cartpl] dilewati: ...`).
- `render.py` punya flag env: `SSAA=2` (2x2 supersampling langit+jalan, +0,65 s/frame),
  `MB_CARS=3` (motion blur mobil lewat 3 sub-waktu).
- **Jangan pernah memberi `ts` negatif ke `Wd.sun_dir`**: `sun_el` memakai
  `(t/60)**1.15`, dan t negatif menghasilkan bilangan kompleks yang meledak
  sebagai `TypeError: must be real number, not complex`. Klamp ke >= 0.
- Angka geometri di `cartpl/builder.py` HARUS berasal dari spec: ada test
  `test_no_magic_numbers_in_builder` yang menolak literal desimal baru.
  Tambahkan ke `templates/cars/_base.json` DAN ke `templates/schema/v1.json`
  (`required` maupun `properties`), lalu ke `cartpl/estimate.py` bila jumlah
  quad berubah (test estimasi menuntut selisih < 5%).
- Tidak bisa "melihat" gambar: verifikasi selalu kuantitatif lewat
  `work/cmp.py` (region_stats) dan `work/zoom.py` (statistik crop).
  Nama file `work/inspect.py` membayangi modul stdlib `inspect` — jangan.
- **Encode final car-chase: crf 23,5 + `-x264-params aq-mode=3`, preset slow.**
  crf 24 (default lama di `make.sh`) membuang tekstur: tepi Laplacian turun
  8,1 -> 2,3 pada klip yang sama. crf 20 mempertahankan detail (8,1) tapi
  ~76 MB. crf 23,5 + aq3 = ~19 MB dengan tepi 3,1-4,8. Ukur dengan
  `|Laplacian|.mean()` pada frame hasil `ffmpeg -ss`.
- `ffprobe` TIDAK ada di sandbox ini (hanya `ffmpeg`). 4 test audio gagal
  palsu karenanya. Perbaikan: `pip install static-ffmpeg` lalu symlink
  `.../static_ffmpeg/bin/linux/{ffmpeg,ffprobe}` ke `~/.local/bin/`.
  Suite jadi **183 lulus, 0 gagal**.
## Kenapa bug lolos (root cause, bukan tebakan)
- CI lama HANYA `npm install` + `build:studio`. Build statis tidak menyentuh
  logika pipeline, jadi `TypeError: complex` di renderer dan crf yang
  menghapus detail bisa masuk `main` dan ter-deploy tanpa ada yang gagal.
  Sekarang `.github/workflows/ci.yml` menjalankan typecheck + npm test +
  pytest + build pada push & PR.
- Tidak ada `requirements.txt`: lingkungan baru kehilangan numpy/cv2/pytest
  dan 180+ test Python tak bisa jalan sama sekali. Sekarang ada
  `requirements.txt` + `requirements-dev.txt`.
- `src/core/env.ts` dulu hanya memulihkan `ffmpeg`, BUKAN `ffprobe`. Sandbox
  tanpa ffprobe membuat 4 test audio gagal dengan pesan menyesatkan
  ("berkas tidak terbaca sebagai audio"). Sekarang keduanya dicari, termasuk
  `~/.local/bin`.
- `./scripts/check.sh` = gerbang lokal satu perintah (typecheck, npm test,
  pytest, build). Jalankan sebelum commit.

## Restore setelah sandbox hilang (2026-11-27, teruji)
- Workspace kosong total (hanya `.openhands/memory`). Repo dipulihkan dari GitHub:
  `git clone --depth 30 https://$GITHUB_TOKEN@github.com/alif121727/ai-agent-engginer.git`
  lalu pindahkan `.git` + isi ke `/workspace/project` (rsync tidak ada; pakai tar).
- `npm ci` cukup (86 paket). `npm run build:studio` -> v hash baru; `npm test`
  **187 lulus** dengan ffmpeg 9.0.2 (imageio) + ffprobe 4.0.2 (ffprobe-static).
- Biner hilang setelah reset. Resep yang berhasil:
  `pip install imageio-ffmpeg` -> salin `imageio_ffmpeg.get_ffmpeg_exe()` ke
  `/workspace/tools/bin/ffmpeg`; `npm i --prefix /tmp/ffp ffprobe-static` ->
  salin `bin/linux/x64/ffprobe` ke folder yang sama. `src/core/env.ts` mencari
  `/workspace/tools/bin`, jadi tidak perlu ubah PATH global.
- `pip install piper-tts` lalu `./scripts/fetch-tts-model.sh` (model onnx 63 MB
  gitignored, harus diunduh ulang tiap reset). `~/.local/bin/piper` sudah ada di
  daftar `toolDirs` env.ts.
- `data/studio.db` **tidak** di-commit -> `users` kosong, dashboard 0 proyek.
  Buat akun admin sekali: `POST /api/setup {email,password,username}` (hanya
  boleh saat userCount=0). Dipakai: admin@studio.id / admin123, username `admin`.
- `jobs/` ikut repo (artefak), tetapi `jobs/*/video.mp4` gitignored -> tidak ada
  video hasil render lama. Video galeri tetap ada di `netlify-site/video/` dan
  disajikan `/video/*` oleh server.
- `scripts/serve.sh` default `APP_URL` masih menunjuk sandbox lama
  (`work-1-lxpwikokempxmoli`). Sudah diganti ke host sekarang
  (`work-1-dqfkjmazfavmzfjk`); kalau host berubah lagi, ubah baris itu.
- Uji asap pasca-restore (2026-11-27): job `1fd6d407b5d641dbad9342417ffe06a7`
  (Mazda RX-7 FD3S, 30 dtk, mode final) selesai `done`, QA 26/26 tanpa gagal,
  video 1920x1080 h264 + AAC stereo, 27,6 MB, RMS -18,1 dB (narasi Piper ada).
  Artinya jalur penuh API -> worker -> render -> QA hidup setelah reset.
- "Buat ulang" proyek yang hilang = POST /api/jobs lagi dengan brief yang sama
  (baca `artifacts/script.json` model + `plan.json` durationSec/aspect/theme).
  Foto asli ada di `assets/own/<slug>/` (ikut git) sehingga hasilnya sama;
  artefak baru hanya ~60 KB dan aman di-commit, sedangkan `video.mp4` tetap
  gitignored. Contoh: job 753b0220 (Porsche 911 GT3 RS, 30 dtk, QA 26/26).
- Baris proyek TIDAK bisa dipulihkan dari artefak secara otomatis; DB harus
  dibuat ulang. Artefak lama tetap berguna sebagai sumber brief/naskah.
## Kantor Agen (studio/src/pages/AgentOffice.tsx)
- Halaman `#/kantor` meniru contoh `Kantor Agent IG.html` (mockup 3 ruang,
  pixel-art canvas, jam, hex 9 agen) tetapi **diisi data nyata**: status tahap
  dari `/api/jobs`, `script.json`, `qa.json`, `render-result.json`, dan log dari
  `/api/jobs/:id/events`.
- Metrik penonton TIDAK ditampilkan (tidak ada akun platform) — jangan tambah
  angka karangan seperti di mockup.
- Butuh dua metode baru di `StudioApi`: `getEvents()` dan `getArtifact()`.
  Mode demo mengembalikan kosong/null supaya UI tidak mengaku punya artefak.
- Tombol "Setujui video" memanggil `api.publish()` (dry-run) — bukan unggah asli.
## Mode demo sudah DIHAPUS (2026-11-27)
- `pickApi()` tidak pernah mengembalikan `DemoStudioApi` lagi: kandidat
  (`?backend=`, pilihan tersimpan, `__STUDIO_API__`, `__STUDIO_URL__`, origin)
  diprobe; kalau semua gagal, UI tetap memakai `HttpStudioApi` supaya error
  kelihatan. `DemoStudioApi` hanya dipakai tes.
- Banner merah `BackendBanner` (components/shell.tsx) muncul saat
  `/api/health` gagal, dengan input alamat + "Simpan & muat ulang".
- Penyebab situs Pages tampak demo: `LINKS.studio` menunjuk host sandbox lama
  (`work-1-lxpwikokempxmoli…`, mati). Sekarang default = host aktif, dan
  `pages.yml` membekukan `vars.STUDIO_URL` bila variabel repo diisi.
- Backend kini mengirim CORS untuk `https://alif121727.github.io` dan
  `https://agent-studio-ai.netlify.app` secara default (`DEFAULT_CORS_ORIGINS`
  di src/api/server.ts); tanpa itu Pages tidak bisa memanggil API sama sekali.
- Verifikasi: `curl -H "Origin: https://alif121727.github.io" .../api/health`
  harus memuat `Access-Control-Allow-Origin`.
## Backend container (diuji 2026-11-27)
- `docker build -t ai-studio-otomotif .` berhasil (1,89 GB). Jalankan dengan
  `-v <host>:/var/data -e STUDIO_DATA_DIR=/var/data -e DB_PATH=/var/data/db/studio.db
   -e WORKER_IN_PROCESS=1 -e SESSION_SECRET=...`.
- Di dalam container: ffmpeg `/usr/bin/ffmpeg`, piper `/usr/local/bin/piper`,
  model TTS ikut ter-bake. Render 30 dtk: 9/9 tahap, QA 26/26, h264 1920×1080 +
  AAC, 28,7 MB, narasi RMS −19,2 dB.
- `STUDIO_DATA_DIR` (src/core/fsx.ts) memindahkan `jobs/` + `data/`; wajib
  dipasang ke volume, kalau tidak akun & video hilang saat restart.
- Berkas deploy: `render.yaml` (disk /var/data), `fly.toml` (/data),
  `railway.toml`, `.github/workflows/image.yml` (GHCR manual/tag),
  panduan lengkap `docs/DEPLOY-BACKEND.md`.
- Docker daemon sandbox TIDAK jalan otomatis: `sudo dockerd > /tmp/dockerd.log &`.
- Token GitHub di sesi ini tidak boleh menulis Actions variables (403), jadi
  `STUDIO_URL` harus diisi manual atau pakai `?backend=`.
## Render (pilihan A user, 2026-11-27)
- `render.yaml`: plan `1c-2g` (ID plan Render valid), region singapore, disk
  10 GB di `/var/data`, `STUDIO_DATA_DIR=/var/data`, `DB_PATH=/var/data/db/studio.db`,
  `WORKER_IN_PROCESS=1`, `SESSION_SECRET` generateValue, `APP_URL` sync:false,
  `CORS_ORIGINS` = Pages + Netlify.
- `SESSION_SECRET` WAJIB: `src/visuals/media-sign.ts` melempar error tanpa itu.
  Playback UI sendiri memakai `?token=<sesi>` (401 tanpa token), bukan secret.
- Diuji dengan env persis Render (PORT=10000, /var/data): health OK, preflight
  CORS 204, setup 200 lalu 409, login, render 30 dtk, media 200 27,8 MB.
- Disk persisten hanya di paket berbayar; free tier menghapus DB + video.
## Fly.io (user memilih Fly, 2026-11-27)
- `fly.toml`: `[[vm]] size="shared-cpu-2x" memory="2gb"` (default fly launch
  256 MB → ffmpeg 1080p OOM), `[[mounts]] studio_data -> /data`,
  `STUDIO_DATA_DIR=/data`, `DB_PATH=/data/data/studio.db`,
  `min_machines_running=1` (worker in-process mati kalau mesin di-suspend),
  `kill_signal`/`kill_timeout` = kunci ROOT, wajib SEBELUM tabel pertama
  (kalau ditaruh setelah `[[vm]]` ia jadi milik tabel itu — pernah salah).
- Deploy: `fly apps create`, `fly volumes create studio_data --size 10 --region sin`,
  `fly secrets set SESSION_SECRET=... APP_URL=https://<app>.fly.dev`,
  `fly deploy --ha=false` (SQLite tidak boleh dua mesin).
- Dashboard-only tidak cukup: volume & secret hanya bisa dibuat dari CLI.

## Deploy produksi: Fly.io (app `ai-agent-engginer`, region sin)
- **Bangun image di GitHub, jangan di Fly.** Workflow `Image backend` membuat
  `ghcr.io/alif121727/ai-agent-engginer:latest` (~2,5 menit, paket publik).
  Deploy: `flyctl deploy --image ghcr.io/alif121727/ai-agent-engginer:latest
  --ha=false -a ai-agent-engginer`. Build di builder Fly menggantung lama.
- Workflow itu pernah **mati total** karena baris komentar pembuka tanpa `#`
  (YAML tidak sah) → run gagal 0 dtk dan image tidak pernah ada. Cek
  `gh run list --workflow=image.yml` bila GHCR "image not found".
- Akun trial: **maks 2 vCPU per mesin** (`shared-cpu-4x` ditolak). Shared CPU
  diturunkan ke baseline setelah burst habis → render 30 dtk 1080p butuh
  **12–15 menit**. Pass gabung (rantai xfade) wajib `-preset veryfast`.
- **Health check harus TCP**, bukan HTTP: saat CPU jenuh event loop Node
  tertahan >10 dtk, check HTTP gagal terus, lalu Fly menghentikan mesin
  (`requested_stop=true`) tiap 5 menit di tengah render.
- `auto_stop_machines = "off"` wajib; `min_machines_running = 1` tidak
  menahan mesin tunggal tetap hidup.
- **Worker wajib proses anak** (`src/api/main.ts` spawn
  `src/worker/main.ts`, prioritas below-normal). Render memakai `spawnSync`
  sehingga worker in-process membekukan API.
- `requeueStaleRunning(0)` saat worker start: ambang 15 menit meninggalkan job
  `running` selamanya setelah mesin restart.
- Akun produksi: `admin@studio.id` / user `admin123` / sandi `alif121727`.
- `.dockerignore` mengeluarkan `assets/tts` (62 MB, diunduh di image) dan
  `assets/car-chase` (23 MB).

## Fly: batas mesin trial (mahal dipelajari)
- **Mesin trial Fly dihentikan paksa setiap 5 menit.** Log mentahnya:
  `Trial machine stopping. To run for longer than 5m0s, add a credit card`
  lalu `reboot: Restarting system`. Render 30 dtk butuh >5 menit CPU di
  2 vCPU, jadi job selalu terputus, worker memulihkan job "basi", dan render
  diulang dari awal -> progres terlihat macet di 56%/84% selamanya.
  Ini BUKAN bug pipeline. Solusi: kartu di fly.io/trial, atau render di sandbox.
- `flyctl deploy --image` **mempertahankan health check HTTP lama** di config
  mesin walau `fly.toml` sudah TCP/tanpa check. Hapus lewat Machines API:
  GET lalu POST `/v1/apps/<app>/machines/<id>` dengan `services[].checks` dibuang.
- Memori mesin bisa dinaikkan tanpa ganti CPU: `flyctl machine update <id> --memory 4096`.

## Sumber klip nyata (Pexels/Pixabay/Wikimedia)
- Foto contoh bawaan `assets/own/<slug>/foto-*.jpg` dulu disajikan adapter
  `local`, jadi SELALU menang sebelum sumber klip -> semua "video" keluar dari
  foto. Sekarang foto bawaan ditangani adapter `katalog` yang ditaruh SETELAH
  stok/AI video. Urutan: local -> video-gen -> stock-api -> pixabay ->
  wikimedia -> katalog -> image-gen -> image-gen-free.
- Unggahan pengguna pindah ke `/data/uploads/<slug>` (`paths.uploads`) supaya
  selamat dari deploy; `assets/own` tetap untuk foto bawaan.
- Pixabay cukup kunci gratis dan memberi klip nyata (teruji: 3 klip 2,4-13,2 MB).
  Pilih varian ~1920 px; varian 4K memperlambat decode 2-3x.
- Bukti scene memakai klip nyata: `assets.json` -> `kind: "video"`,
  `provider: "pixabay"`, plus `credit`. Jangan percaya ekstensi berkas saja.

## Render lokal di sandbox (cara cepat membuktikan hasil)
- `piper` hilang setelah reset: `pip install piper-tts` (biner di `~/.local/bin`).
  ffmpeg di `/workspace/tools/bin` (dirapikan `src/core/env.ts`).
- Skrip kerja: `STOCK_API_KEY=... STUDIO_DATA_DIR=/tmp/studio DB_PATH=/tmp/studio/studio.db
  PORT=8099 WORKER_IN_PROCESS=1 node --experimental-strip-types src/api/main.ts`.
  Akun dibuat lewat `POST /api/setup`, lalu masuk `POST /api/login`.
- Di 4 vCPU, job 30 dtk selesai **~2,5 menit** (Fly 2 vCPU butuh >5 menit dan
  kena batas trial). Ini cara tercepat menguji perubahan pipeline.
- Sajikan hasil: `python3 -m http.server 12000 --directory <dir>` ->
  `https://work-1-dqfkjmazfavmzfjk.prod-runtime.all-hands.dev/<berkas>`.

## Pemilihan klip stok (adapters.ts) — pelajaran QA
- **Kunci Pexels user sekarang 401 "Invalid API key"**; kunci Pixabay lama ada
  sebagai secret Fly tapi tidak terbaca lagi (flyctl + token hilang saat reset).
  Tanpa kunci, satu-satunya sumber klip nyata = Wikimedia Commons.
- Wikimedia tanpa filter memberi sampah (CCTV, bodycam polisi, BLM). Yang
  bekerja: kueri `rally car driving`, `rally car`, `cars driving at night`,
  `cars in traffic`, `street traffic`, `motorway traffic`, `highway aerial`,
  `city traffic night`; tolak judul polisi/patroli/kecelakaan/berita; skor
  judul dengan bonus besar untuk `rally|rali|racing|race|circuit`; wajib
  varian transkode >=1280x720 (QA menolak <720p).
- **Tiap scene dijalankan di proses terpisah** — penanda "sudah dipakai" di
  memori TIDAK berlaku; akibatnya 6 scene memakai klip yang sama persis dan QA
  melaporkan "duplicate" dengan hash identik. Solusi: berkas klaim
  (`fs.writeFileSync(..., {flag:'wx'})`) di `<outDir>/.klaim/`.
- Klip "jalan lengang" bisa lolos resolusi tapi nyaris beku -> QA menolak
  (`gerakan-scene-N` skor 0). Saring dengan `measureMotion(out).score < 0.2`
  SEBELUM dipakai, lalu coba kandidat berikutnya.
- `frameSharpness` tanpa normalisasi kontras menilai klip malam "buram"
  (skor 1). Tambah `normalize=smoothing=0` -> klip malam 8, scene terang
  26-68 (ambang 8 tetap).

## web-agen-studio (Python, SUPER PROMPT v2)
- Video: scene graph L0-L7 dirender per frame (`pipeline/video/scenes.py`). Kunci komposisi:
  road_top 0.54H, hero 0.21W, mobil lain 0.15W × skala lane (0.90+0.06·lane). Hero terlalu
  besar = mobil antar-lane tumpuk.
- Gate video ada di `tests/check_video.py` (durasi, codec, gerak antar frame, fade, overtake,
  hero sendirian). Jalankan tiap habis render; jangan percaya "kelihatannya bagus".
- STT gate: `openai-whisper` model `small` (faster-whisper gagal di Py3.13). Bandingkan teks
  yang sudah dinormalisasi di kedua sisi, dan sisipkan spasi pada "500nm" sebelum normalisasi.
- Piper: stdin harus diakhiri "\n"; pakai `--length_scale 1.12 --sentence_silence 0.35`.
  Kata yang masih salah: "malam"->"Malang", "torsi"->"tosi". PS->"tenaga kuda", QA->"kualitas".
- Narasi opsional: `render.py --narasi "teks"`; tanpa flag tidak ada suara orang.
  Studio lama: centang Voiceover mengirim `narasiSuara` (bawaan mati).
- Referensi UI `Kantor Agent IG.html` ada di root repo (3 kartu ruang + canvas pixel-art,
  jam, toggle sapaan, tombol setujui, log bergulir).
- Versi 3D: kamera pinhole `Camera.ground_distance` (baris layar -> jarak Z) untuk jalan;
  kamera DIAM dan dunia yang bergerak (bangunan wrap 286 m). Marka lane di ±LANE_W/2.
  Jebakan: slice numpy berindeks negatif mengecat seluruh baris (garis putih selebar layar).
- Sanbox reset menghapus /tmp/publik DAN server 12000. Recreate dir + `python3 -m http.server 12000 --directory /tmp/publik &`.
- Shading quad pakai abs(normal·L); winding tidak konsisten (atap mobil pernah gelap).
- Pantulan aspal: lipat y 0,42 (bukan 1,0) + z-0,35, lewat overlay RGBA; PIL polygon
  RGBA langsung tidak memblend.
- `scripts/serve_ui.py` = server statis + /api/status + /api/jobs (baca report.json).
- Kunci OpenAI user: /v1/models 200 tapi completion 429 `insufficient_quota`
  (saldo 0) -> teks video ditulis tangan di `data/tagline.json`.
- Pagar pembatas 3D: lewati segmen z<6,5 m (kalau tidak, jadi dinding raksasa).
- `postfx.grade` butuh clamp luma; pangkat pecahan NaN -> frame hitam.
- edge-tts 403 permanen di sandbox -> TTS = piper (model `id_ID-news_tts-medium`).
- faster-whisper + av baru bentrok; dekode audio lewat ffmpeg f32le lalu
  `model.transcribe(ndarray)`. Ini cara STT balik untuk WER.
- Pole `narasi_info` harus diinisialisasi sebelum cabang `--no-audio`.
- Segmen video ditulis `.tmp.mp4` + `os.replace`; resume cek ffprobe.
- Jangan `git add -A` sebelum memastikan `dist/` dan `assets/tts/*.onnx` diabaikan.
- gTTS BUKAN diblokir di sandbox ini (translate.google.com 200) dan lebih wajar
  dari piper; edge-tts tetap 403. Rantai TTS memilih mesin lewat WER, bukan urutan.
- Naskah AI tanpa saldo: llama-cpp-python + Qwen2.5-1.5B GGUF (assets/llm,
  gitignored). Pakai create_chat_completion + few-shot + retry.
- Setiap mesin TTS menulis .tmp lalu os.replace; edge-tts menimpa output 0 byte.
- Docker tersedia via sudo; Dockerfile web wajib COPY out/ dan logs/video-check/.
- Prefix `.gguf` dan `assets/llm/` harus gitignored (limit GitHub 100 MB).

## Ronde 2 (28-11-2026): lalu lintas, mesh, agen, verifikasi angka
- **ffprobe tidak ada** di sandbox; ukur loudness dengan
  `ffmpeg -af volumedetect` lewat `_ffmpeg()` di `pipeline/video/narasi.py`
  (PATH shell tidak memuat ffmpeg; biner di `/workspace/tools/bin`).
- **Tabrakan** diuji tanpa render: `tests/check_tabrakan.py` menjalankan 900
  frame simulasi (~0,1 dtk), laporan `logs/tabrakan-check.json`
  (`pelanggaran`, `jarak_min_saat_sejalur`). Kendaraan sekarang punya kecepatan
  sendiri; hero mengerem kalau celah < ambang.
- **`sidik_sumber()` menyertakan `chunk`**, jadi render dengan `--chunk` lain
  tidak bisa memakai segmen lama (aman, tapi boros ~9 menit).
- **`scripts/serve_ui.py` default menyajikan `/tmp/publik`**; itu salinan basi.
  Selalu `--dir dist`, kalau tidak video lama yang tersaji (aturannya beda
  ukuran berkas — cek `Content-Length` terhadap `ls -la dist/hero.mp4`).
- **GitHub Pages hanya berisi UI studio** (SPA dari `netlify-site/`), bukan
  video; `hero.mp4` di Pages memang 404. Video disajikan server port 12000
  yang menyajikan `dist/`.
- Bayangan mobil: elips 1,0×96 + 1,16×32 alpha. Skala 1,5 membuat noda abu-abu
  besar di samping bodi karena terlihat di luar siluet mobil.

## Deploy Fly (28-11-2026, selesai)
- App nyata user: **`ai-agent-engginer`** (org `personal`,
  aliffadilah966@gmail.com, region `sin`, machine shared-cpu-2x/2048MB).
  `fly.toml` sudah diarahkan ke nama ini; app `studio-agen-video` tidak dipakai.
- Token user berbentuk `FlyV1 fm2_…` (deploy token, `@tokens.fly.io`), dipakai
  lewat `FLY_API_TOKEN`. App sempat `suspended`; `flyctl machine start <id>`
  menghidupkan lagi tanpa ubah billing.
- **`--remote-only` (builder Depot) macet tanpa pesan** setelah semua layer
  ter-push (proses idle 10+ menit, log tidak bertambah). Yang berhasil:
  `sudo -E HOME=/root FLY_API_TOKEN=… PATH=/usr/local/bin:/usr/bin:/bin
  tools/bin/flyctl deploy -a ai-agent-engginer --local-only --ha=false --yes`
  (~100 dtk, image 647 MB, lease lama "lease not found" itu wajar).
- Verifikasi deploy: `curl -I …/hero.mp4` harus `24262632`; `/api/status`
  harus `gerbang.lulus=true`. Jangan percaya "Visit your newly deployed app".
- `auto_stop_machines = stop`, `min_machines_running = 0` → mesin tidur saat
  sepi dan `machine list` menampilkan `stopped` walau deploy sehat.
- flyctl dipasang di `web-agen-studio/tools/bin/flyctl` (gitignored lewat
  `.dockerignore`, 108 MB — jangan ikut konteks Docker).

## Renderer 3D: kamera, culling, dan efek (mahal dipelajari 28-11-2026)
- Kamera ada **10,5 m di belakang hero**. Mobil yang mundur ke `z = -7` cuma
  3,7 m dari kamera: bodinya menutupi sepertiga layar sebagai bidang abu
  terang. Batas benar: `traffic.Z_BELAKANG = -3,0`, dipakai simulasi DAN
  renderer (bodi, bayangan, pantulan). Dulu `z >= -9` untuk gambar dan
  `Z_NEAR = -16` untuk simulasi — jangan kembalikan.
- Gerbang penutup raksasa: `tests/check_video.py` mengukur `terang_maks_persen`
  (luas piksel luma > 200 di 7 titik waktu). Sehat 2,66%, artefak lama ~30%.
  Ambang 6%.
- **Verifikasi visual wajib di frame penuh**, bukan hanya angka ringkasan: dua
  bug besar (penutup raksasa, streak lensa) hanya terlihat di frame 1920x1080.
- Streak lensa (`kilau`) sudah dicoba dan **dibuang**: di langit malam garisnya
  terbaca sebagai goresan film. Efek hanya dipertahankan kalau terbaca benar.
- Kabut ban (`pipeline/video/vfx.py`): sprite radial `_butir()` (lingkaran
  keras = bola lampu, bukan uap). `alfa()` = naik 50 ms lalu turun ke nol tepat
  di umur (0,45–0,95 dtk). `butir_aktif()` mengembalikan (px,py,r,alfa) supaya
  siklus hidup bisa diuji tanpa gambar. Radius (6+72*umur)*skala, alfa puncak
  ~150; 8 butir/frame → 171 butir terlihat, puncak 26 ms/frame di 1080p.
- `SceneGraph(..., vfx_on=False)` dipakai gerbang untuk mengukur kontribusi
  efek; grain memakai rng bersama sehingga urutan render kedua SceneGraph
  harus sama.
- Render 30 dtk @1080p = **555–602 dtk**; narasi gTTS ~2,5 menit. `run_all`
  sekarang 12 tahap (tambah `uji VFX`).

## Uji Node (npm test) — jebakan waktu
- `requeueStaleRunning(0)` memakai `updated_at < now`; kalau klaim dan pemulihan
  jatuh di milidetik yang sama, job "tidak basi" → CI gagal acak (hijau di
  cff4cbb, gagal di 02af330). Sekarang `<=` + parameter `sekarang` agar uji tepi
  deterministik. Pola umum: **jangan uji perbandingan waktu tanpa mematok jam.**
- `npm test` = `node --experimental-strip-types tests/run.ts`, 189 pemeriksaan.
  Untuk membuktikan uji baru menggigit: kembalikan kode lama sementara, jalankan,
  pastikan gagal, lalu pulihkan.

## Reset sandbox & preflight (2026-11-28)
- Satu perintah pemulihan: `bash scripts/ensure-tools.sh` (ffmpeg+ffprobe+Piper)
  lalu `bash scripts/preflight.sh`. Ini juga mengingatkan `pip install -r
  requirements-dev.txt` bila pytest hilang (reset menghapus paket pip).
- `ensure-tools.sh` sekarang mencari `tools/bin`, `/workspace/tools/bin`,
  `/opt/piper/bin`; dulu hanya static_ffmpeg/imageio → laporan "ffmpeg belum
  lengkap" palsu.
- **Jangan menaruh `tools/venv/bin` di depan PATH**: venv hanya berisi
  piper-tts, `python3` jadi tanpa pytest. Pakai `PIPER_BIN` (+ `PIPER_MODEL`).
- `src/core/preflight.ts` (+ `scripts/preflight.sh`, `logs/preflight.json`):
  cek alat, saldo LLM (cache 10 mnt), kunci video, klaim fotoreal. Blokir hanya
  bila `REQUIRE_*`/`PHOTOREAL_REQUIRED=1`. Worker memanggilnya saat start.
- `llmReady()` fail-closed hanya untuk saldo 0 / kunci ditolak; balasan tanpa
  `is_available` = tidak diketahui (jangan blokir). Kode alasan stabil:
  `no_llm_key`, `deepseek_http_402_balance_zero`, `llm_key_rejected`,
  `llm_timeout`, `llm_failed`, `missing_paid_video_key`.
- Metadata jujur: `script.json` (`script_source`, `fallback_reason`,
  `llm_balance_usd`), `render-result.json`/`meta.json` (`video_provider`,
  `renderer`, `photoreal:false`). Uji terima T21 (kini 21/21) menolak klaim
  fotoreal.
- Render hero deterministik (byte identik); `--no-audio` menghasilkan berkas
  berbeda — jangan dipakai untuk meta `hero.mp4`.
- **Fly 404 di `/api/health` bukan app mati.** `ai-agent-engginer.fly.dev/`
  menjawab 200 tetapi menyajikan galeri demo **Python** (`web-agen-studio`),
  karena `web-agen-studio/fly.toml` dulu memakai nama app yang SAMA dengan
  `fly.toml` akar. App galeri kini `ai-agent-engginer-render`. Jangan samakan
  nama app lagi; cek dengan `scripts/verify-fly.sh` (exit 3 = aplikasi lain).
- `/api/health` membawa `version` (ARG `GIT_SHA` dari image.yml) + `startedAt`.
  `scripts/verify-fly.sh` = health ok + version==HEAD + `/` halaman studio.
  `scripts/deploy-fly.sh` memanggilnya; jangan klaim deploy sukses tanpa itu.
- Bukti artefak: image `ghcr.io/alif121727/ai-agent-engginer:<sha>` dijalankan
  dengan env fly.toml → health 200 `{ok,ffmpeg:true,version:<sha>}` dan UI
  "Agent Studio AI — Studio Video Otomotif". Docker di sandbox perlu
  `sudo -n docker` (socket root-only).

## Topologi deploy (2026-11-28, final)
- `ai-agent-engginer-api.fly.dev` = API Node + worker (image GHCR, mesin
  shared-cpu-2x 2GB, volume `studio_data` 10GB di sin, region sin).
- `ai-agent-engginer.fly.dev` = galeri demo Python (MODE DEMO), JANGAN ditimpa.
- `fly.toml` akar kini `app = "ai-agent-engginer-api"`; `studio/src/links.ts`
  `LINKS.studio` juga menunjuk ke app -api (kalau salah, UI bicara ke galeri
  dan semua /api/* jadi 404).
- `scripts/deploy-fly.sh` menerima sesi `fly auth login` (token tidak wajib),
  mencari flyctl di `web-agen-studio/tools/bin`, dan default app =
  `ai-agent-engginer-api`.
- `scripts/verify-fly.sh` sadar-ancestor: image dari commit N sah walau HEAD
  sudah maju beberapa commit dokumentasi (yang dicek: apakah `src/ studio/
  public/ assets/ Dockerfile package*.json` berubah sejak image).
- `STUDIO_URL` variabel repo tidak bisa dibuat dengan GITHUB_TOKEN worker (403);
  alamat backend dibekukan lewat `LINKS.studio` saat `npm run build:studio`.

## E2E render terbukti (2026-11-28)
- Jalur UI = HTTP API: `POST /api/setup` → `POST /api/login` (cookie) →
  `POST /api/jobs {brief:{model,durasi,narasiSuara}}` → poll `GET /api/jobs/:id`
  → `GET /api/jobs/:id/file/video.mp4` (butuh cookie; tanpa itu 401).
- Hasil nyata: 30,000 s, 1920x1080, h264+aac, ~28 MB, QA 26 cek lulus, render
  final ~4-5 menit di 2 vCPU. Diulang di dalam image GHCR (sama dengan Fly).
- **Narasi hanya dibuat bila brief `narasiSuara: true`** (`inginNarasi` di
  `src/pipeline/script.ts`). Tanpa flag itu storyboard tetap punya `voiceover`
  tapi `audio/narration/` tidak ada — bukan bug, jangan dilaporkan sebagai
  "video senyap". Dengan flag: `audio/narration/narration.wav` + scene-0N.wav,
  RMS narasi ≈ -21 dB, cek QA `narasi-ada` muncul.
- Persistensi: restart proses dengan `STUDIO_DATA_DIR` sama → job tetap ada,
  unduhan sha identik. Itu padanan restart mesin Fly (volume /data).
- **Metadata lama bohong**: aset `wikimedia` ditulis `renderer:
  penyedia_eksternal+ffmpeg`, `fallback_reason: null`. Sekarang
  `src/render/provenance.ts` → `stok_arsip+ffmpeg` +
  `stock_footage_not_photoreal`; `penyedia_ai+ffmpeg` hanya bila ada penyedia
  berbayar; `photoreal` selalu false. Tabelnya ada di README.
- Preflight piper dulu hanya `which piper` → laporan palsu di sandbox;
  sekarang `resolvePiperBin()` (PIPER_BIN, tools/venv, /opt/piper, PATH).


## Banner "backend tidak terjangkau" itu bug, bukan server mati (2026-11-28)
- `/api/health` dulu men-spawn `ffmpeg -version` **tiap panggilan** -> TTFB
  1,5-2,2 dtk di mesin Fly 2 vCPU (connect+TLS cuma 80 ms). Sekarang hasilnya
  di-cache 60 dtk (`ffmpegAvailable`, `resetFfmpegCache()` untuk tes).
- `probeBackend` di studio dulu sekali coba, tenggang 4 dtk. Sekarang
  `[4000, 8000, 8000]` dengan jeda 300 ms.
- Cara memastikan bundel Pages memuat perbaikan: cari `AbortSignal.timeout`
  dan `[4e3,8e3,8e3]` di `assets/studio.js?v=<hash>`; angka di-minify jadi
  `8e3`, jadi grep "8000" GAGAL padahal ada.
- Bukti browser: dari origin github.io, `POST /api/login` dengan kredensial
  salah menampilkan "username/email atau password salah" (bukan banner, bukan
  500) -> jalur UI->API produksi sehat; yang belum terbukti hanya kata sandi
  akun asli.
- Sesi `flyctl` di sandbox **hilang setiap reset** (`no access token
  available`); deploy API butuh `flyctl auth login` (persetujuan kode device)
  atau `FLY_API_TOKEN`.
- Reset sandbox juga menghapus paket pip: `pytest`, `jsonschema`, `pillow`,
  `scipy`. Pulihkan dengan `pip install -r requirements-dev.txt scipy`
  sebelum menyimpulkan `scripts/check.sh` gagal.
