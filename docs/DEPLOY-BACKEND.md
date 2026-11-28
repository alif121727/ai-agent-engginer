# Deploy backend (render sungguhan)

Situs GitHub Pages hanya berisi UI. Video **tidak** bisa dirender di sana:
render butuh ffmpeg, Piper (narasi), worker, dan SQLite. Semua itu ada di
image Docker repo ini (`Dockerfile`), dan sudah diuji end-to-end.

## Bukti image ini bekerja

Dibangun lokal (`docker build -t ai-studio-otomotif .`, 1,89 GB) lalu
dijalankan dengan volume kosong:

| Pemeriksaan | Hasil |
| --- | --- |
| `GET /api/health` | `{"ok":true,"connection":"ONLINE","db":"sqlite","ffmpeg":true}` |
| `ffmpeg` / `piper` di dalam image | `/usr/bin/ffmpeg`, `/usr/local/bin/piper` |
| Model TTS | `assets/tts/id_ID-news_tts-medium.onnx` (61 MB) ikut ter-bake |
| Render 30 dtk (Porsche 911 GT3 RS) | selesai, 9/9 tahap `done` |
| QA | 26/26 lulus, 0 gagal |
| Berkas video | h264 1920×1080 + AAC stereo, 30,03 dtk, 28,7 MB |
| Narasi benar-benar ada | RMS audio −19,2 dB (bukan senyap) |

Artinya: container ini bisa langsung dipakai host mana pun yang mendukung
Docker + volume persisten.

## Yang wajib persisten

| Path | Isi |
| --- | --- |
| `/data/data/studio.db` | akun, sesi, daftar job |
| `/data/jobs/<id>/` | artefak, audio, `video.mp4` |

Keduanya diarahkan lewat `STUDIO_DATA_DIR=/data` (lihat `src/core/fsx.ts`).
Tanpa volume, semua akun dan video hilang setiap restart/deploy.

## Variabel lingkungan

| Variabel | Nilai | Kenapa |
| --- | --- | --- |
| `PORT` | `8080` | Port yang dibaca `src/api/main.ts` |
| `SESSION_SECRET` | acak ≥ 32 karakter | Tanda tangan sesi & tautan media |
| `STUDIO_DATA_DIR` | `/data` | Menyatukan DB + jobs di volume |
| `DB_KIND` | `sqlite` | Cukup untuk satu mesin |
| `DB_PATH` | `/data/data/studio.db` | Lokasi DB di volume |
| `WORKER_IN_PROCESS` | `1` | Worker ikut proses API (host satu container) |
| `CORS_ORIGINS` | `https://alif121727.github.io,https://agent-studio-ai.netlify.app` | UI statis boleh memanggil API |
| `APP_URL` | URL publik backend | Dipakai tautan absolut & HSTS |

Opsional: `TTS_API_KEY` (ElevenLabs) kalau ingin suara cloud; tanpa itu Piper
lokal yang dipakai. `LLM_BASE_URL`/`LLM_API_KEY`/`LLM_MODEL` untuk naskah LLM
(tanpa itu naskah disusun lokal dan dicatat di `script.json`).

## Render — langkah klik (pilihan A)

### Sebelum mulai

- Repo harus publik atau akun Render sudah diberi akses ke repo privat.
- Paket minimal **1 CPU / 2 GB (`1c-2g`)**. Disk persisten tidak tersedia di
  free tier; dengan free tier akun dan video hilang setiap restart.
- Perkiraan biaya: `1c-2g` ± USD 25/bulan + disk 10 GB ± USD 2,5/bulan.

### Langkah

1. Buka <https://dashboard.render.com/blueprints> → **New Blueprint Instance**.
2. Hubungkan akun GitHub, pilih repo `alif121727/ai-agent-engginer`, branch `main`.
3. Render membaca `render.yaml` dan menampilkan satu service `studio-ai-otomotif`
   (runtime Docker, disk `studio-data` 10 GB di `/var/data`). Klik **Apply**.
4. Tunggu build pertama ± 8–12 menit (npm install, Piper, unduh model TTS 61 MB,
   bundel studio). Log berakhir dengan `studio dibangun: ...` lalu `API + UI berjalan`.
5. Buka tab **Environment** → isi `APP_URL` dengan URL service, mis.
   `https://studio-ai-otomotif.onrender.com` (https, tanpa garis miring di akhir).
   `SESSION_SECRET` sudah dibuat otomatis oleh blueprint.
6. Buka `https://<service>.onrender.com/api/health` → harus
   `{"ok":true,"connection":"ONLINE","db":"sqlite","ffmpeg":true}`.
7. Buka `https://<service>.onrender.com/` → layar **Daftar** (setup hanya terbuka
   selama belum ada akun). Buat akun admin pertama.
8. Sambungkan situs Pages ke backend baru (lihat bagian berikut).

### Yang sudah diatur `render.yaml`

| Env | Nilai | Alasan |
| --- | --- | --- |
| `WORKER_IN_PROCESS` | `1` | Worker render ikut proses API |
| `SESSION_SECRET` | dibuat otomatis | Tanda tangan sesi + URL media; tanpa ini video tidak bisa diputar |
| `APP_URL` | diisi manual | Cookie `Secure` + tautan media absolut |
| `CORS_ORIGINS` | Pages + Netlify | UI statis boleh memanggil API |
| `STUDIO_DATA_DIR` | `/var/data` | DB + `jobs/` di disk persisten |
| `DB_PATH` | `/var/data/db/studio.db` | Lokasi DB eksplisit |

### Kalau build atau health gagal

| Gejala | Penyebab yang pernah terjadi |
| --- | --- |
| Build gagal di `npm ci` | `package-lock.json` tidak sinkron — jalankan `npm install` lalu commit |
| Build gagal di `build:studio` | Berkas media di `netlify-site/` tidak lengkap; build Docker memakai `MEDIA_OPTIONAL=1`, jadi pastikan env itu tidak dihapus dari `Dockerfile` |
| Health 502, log `Cannot find module` | Image dibangun dari commit lama; klik **Manual Deploy → Clear build cache & deploy** |
| Video tidak bisa diputar (401) | `SESSION_SECRET` kosong atau berubah setiap deploy |
| UI bilang "Backend tidak terjangkau" | `CORS_ORIGINS` tidak memuat origin situs yang dibuka |
| Render lambat/`OOM` saat render 1080p | Paket terlalu kecil; naikkan ke `2c-4g` |

### Setelah backend hidup

1. Buka Pages dengan `https://alif121727.github.io/ai-agent-engginer/?backend=https://<service>.onrender.com`
   sekali — alamat tersimpan di peramban.
2. Atau isi variabel repo `STUDIO_URL` (Settings → Secrets and variables → Actions
   → Variables) supaya alamat ikut dibekukan saat build Pages berikutnya.
3. Uji dari UI: login → **Buat Video** → tunggu status `done` → putar videonya.

## Fly.io — langkah yang benar

App yang dipakai: **`ai-agent-engginer-api`** (lihat `fly.toml` di akar repo).

Dua app, dua peran — jangan ditukar:

| App | Isi | URL |
| --- | --- | --- |
| `ai-agent-engginer-api` | API Node + worker render (image `ghcr.io/...`) | https://ai-agent-engginer-api.fly.dev |
| `ai-agent-engginer` | galeri demo Python (statis, MODE DEMO) | https://ai-agent-engginer.fly.dev |
Satu perintah sudah cukup; skripnya idempoten (app, volume, secret tidak
dibuat ulang) dan **memverifikasi dirinya sendiri** setelah deploy.

### Dari Windows (PowerShell) — autentikasi

```powershell
fly auth login          # buka browser, jangan tempel token ke chat
fly auth whoami         # harus mencetak email akun Fly Anda
```

### Lalu dari WSL/Git Bash di folder repo

```bash
# Deploy + verifikasi dalam satu langkah
./scripts/deploy-fly.sh

# Atau verifikasi saja, kapan pun, tanpa token:
./scripts/verify-fly.sh
```

`verify-fly.sh` keluar 0 hanya bila ketiganya benar:

1. `GET /api/health` → 200 dan `"ok":true`
2. `version` dari health **cocok dengan `git rev-parse HEAD`** — bukti yang
   menjawab memang kode di repo, bukan image lama
3. `GET /` → 200 dan berupa halaman studio

Kode keluar `3` berarti URL itu **menyajikan aplikasi lain** (lihat bagian
"404 di /api/health" di bawah).

### Kalau tidak memakai skrip

```bash
fly apps create ai-agent-engginer-api      # sekali saja; tolak "taken" = sudah ada
fly volumes create studio_data --size 10 --region sin   # HARUS region sin
fly secrets set SESSION_SECRET=$(openssl rand -hex 32)
fly secrets set APP_URL=https://ai-agent-engginer-api.fly.dev
fly deploy --ha=false
curl -s https://ai-agent-engginer-api.fly.dev/api/health
```

`fly.toml` yang dipakai:

| Bagian | Isi | Alasan |
| --- | --- | --- |
| `[[vm]]` | `shared-cpu-2x`, `2gb` | ffmpeg 1080p OOM di 256 MB (default `fly launch`) |
| `[[mounts]]` | `studio_data` → `/data` | DB + `jobs/` persisten |
| `STUDIO_DATA_DIR` | `/data` | Semua data pengguna di volume |
| `min_machines_running`, `auto_stop_machines` | `1`, `off` | Worker render mati kalau mesin di-suspend saat tidak ada trafik |
| `kill_timeout` | `60` | Deploy tidak memutus ffmpeg di detik pertama |

### 404 di `/api/health` — bukan berarti app mati

Gejala yang pernah terjadi: `https://ai-agent-engginer.fly.dev/` menjawab 200
tetapi menampilkan **galeri demo Python**, dan `/api/health` membalas 404
dengan halaman gaya `http.server`.

Penyebabnya: `web-agen-studio/fly.toml` dulu memakai **nama app yang sama**
dengan `fly.toml` di akar. App terakhir yang di-deploy menang, dan yang menang
adalah galeri Python. Sekarang app galeri dipisah menjadi
`ai-agent-engginer-render`; jangan pernah menyamakannya lagi.

| Gejala | Penyebab |
| --- | --- |
| `/api/health` 404 + halaman galeri | App menjalankan galeri Python → `./scripts/deploy-fly.sh` untuk menimpa dengan image API |
| `Error: app name is already taken` | Nama app unik global — ganti `app` di `fly.toml` lalu ulangi |
| `no volumes found in region sin` | Volume dibuat di region lain; buat di `sin` atau ubah `primary_region` |
| Health check gagal, log `Cannot find module` | Build dari commit lama — `fly deploy --no-cache` |
| Log `SESSION_SECRET belum diisi` | Secret belum di-set |
| Render putus di tengah jalan | Mesin di-suspend: pastikan `min_machines_running = 1` |
| `OOMKilled` saat render | Naikkan `memory` di `[[vm]]` ke `4gb` |
| Login berhasil, video 401 | URL media butuh `?token=` sesi; pakai UI, bukan URL mentah |
| `verify-fly.sh` bilang versi ≠ HEAD | Deploy belum mengganti image; tunggu rollout atau `fly deploy --image ghcr.io/alif121727/ai-agent-engginer:latest` |

### Setelah hidup

Buka `https://alif121727.github.io/ai-agent-engginer/?backend=https://<app>.fly.dev`
sekali, atau isi variabel repo `STUDIO_URL` supaya ikut dibekukan saat build
Pages berikutnya. Lalu daftar akun admin pertama di `https://<app>.fly.dev/`.

## Railway

1. **New Project → Deploy from GitHub repo** (Railway membaca `railway.toml`).
2. Tambahkan **Volume** dengan mount path `/data`.
3. Isi variabel dari tabel di atas (`SESSION_SECRET` acak, `STUDIO_DATA_DIR=/data`).
4. Healthcheck `/api/health` sudah diatur di `railway.toml`.

## VPS sendiri (docker compose)

```bash
cp .env.example .env      # isi SESSION_SECRET, CORS_ORIGINS, APP_URL
docker compose up -d --build
curl localhost:8080/api/health
```

`docker-compose.yml` memasang `./data`, `./jobs`, `./assets` sebagai volume,
jadi data tetap ada saat container dibuat ulang. Pasang reverse proxy
(Caddy/Nginx) untuk HTTPS.

## Menyambungkan situs Pages ke backend baru

Tiga cara, pilih satu:

1. **Variabel repo** `STUDIO_URL` = `https://backend-anda` (Settings → Secrets
   and variables → Actions → Variables). Workflow Pages membekukannya ke bundel
   saat build berikutnya.
2. **URL langsung**: `https://alif121727.github.io/ai-agent-engginer/?backend=https://backend-anda`
   — alamat disimpan di peramban setelah probe berhasil.
3. **UI**: menu **Pengaturan → Alamat backend → Sambungkan**.

Kalau backend mati, studio menampilkan bilah merah "Backend tidak terjangkau"
dan **tidak** berpindah ke data simulasi.

## Mengganti kata sandi di server

```bash
docker exec -it <container> node --experimental-strip-types scripts/reset-password.ts admin@studio.id <password-baru> admin123
```

Argumen ketiga opsional: username baru. Akun di DB sandbox saat ini:
`admin@studio.id` / username `admin123` / kata sandi `alif121727`.

## Memeriksa hasil render tanpa membuka UI

```bash
curl -s -H "authorization: Bearer $TOKEN" "$BASE/api/jobs/<id>" | jq '.job.status, .stages'
ffprobe -v error -show_entries format=duration -show_entries stream=codec_name "$STUDIO_DATA_DIR/jobs/<id>/video.mp4"
```
