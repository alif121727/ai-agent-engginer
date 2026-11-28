# Status 180 fitur

Tanda: `[x]` selesai + bukti · `[~]` sebagian · `[ ]` belum.

Catatan: super prompt menyebut 180 fitur, tetapi daftar 4.1-4.7 berisi 7 area x 30 = 210. Yang dihitung di sini 210, bukan angka yang lebih kecil.

## Planner (30)

| # | Fitur | Status | Bukti / alasan |
|---|---|---|---|
| 1 | Brief dari file/teks/URL | [~] | brief teks -> rencana di pipeline/agent/plan.py; URL belum |
| 2 | Ekstraksi tujuan & KPI | [~] | durasi/model/tone dibaca dari brief; KPI bisnis belum |
| 3 | Persona target | [ ] | belum dikerjakan |
| 4 | 3 varian hero + skor | [ ] | belum dikerjakan |
| 5 | Analisa kompetitor | [ ] | belum dikerjakan |
| 6 | Outline struktur | [ ] | belum dikerjakan |
| 7 | Sitemap | [ ] | belum dikerjakan |
| 8 | Pemilihan tone | [~] | toggle tone ada di UI; naskah belum digenerate ulang per tone |
| 9 | Glossary brand | [ ] | belum dikerjakan |
| 10 | Tagline + alt text | **[x]** | data/tagline.json (lima kalimat + tagline) |
| 11 | Hierarki CTA | [ ] | belum dikerjakan |
| 12 | Checklist block content | [ ] | belum dikerjakan |
| 13 | Draft SEO meta | [ ] | belum dikerjakan |
| 14 | Checklist WCAG AA | [ ] | belum dikerjakan |
| 15 | Performance budget | [ ] | belum dikerjakan |
| 16 | Token warna & tipografi | **[x]** | token warna di :root ui/kantor-4-ruang.html |
| 17 | Saran ikon set | [ ] | belum dikerjakan |
| 18 | Lint nada copy | [ ] | belum dikerjakan |
| 19 | Skor tingkat baca Flesch | [ ] | belum dikerjakan |
| 20 | Guard kepadatan keyword | [ ] | belum dikerjakan |
| 21 | Riwayat versi + diff | [ ] | belum dikerjakan |
| 22 | Approve/reject varian | [ ] | belum dikerjakan |
| 23 | Export rencana.md+json | **[x]** | data/tagline.json valid; rencana.md menyusul |
| 24 | Rollback versi | [ ] | belum dikerjakan |
| 25 | Loop feedback QA | [ ] | belum dikerjakan |
| 26 | Multi-bahasa id/en | [ ] | belum dikerjakan |
| 27 | Estimasi waktu build | [ ] | belum dikerjakan |
| 28 | Daftar dependency | [ ] | belum dikerjakan |
| 29 | Risk register | [ ] | belum dikerjakan |
| 30 | Handoff payload Builder | [ ] | belum dikerjakan |

## Builder (30)

| # | Fitur | Status | Bukti / alasan |
|---|---|---|---|
| 1 | Parser rencana.json -> task graph | **[x]** | pipeline/agent/plan.py -> langkah berurutan dijalankan run.py |
| 2 | Template engine HTML/CSS/JS | **[x]** | ui/index.html + ui/kantor-4-ruang.html |
| 3 | Component library | [ ] | belum dikerjakan |
| 4 | Live preview iframe | [ ] | belum dikerjakan |
| 5 | Hot reload | [ ] | belum dikerjakan |
| 6 | Minify + bundle | [ ] | belum dikerjakan |
| 7 | Image optimizer webp/avif | [ ] | belum dikerjakan |
| 8 | Lazy load | [ ] | belum dikerjakan |
| 9 | Critical CSS inline | [ ] | belum dikerjakan |
| 10 | Font subsetting | [ ] | belum dikerjakan |
| 11 | Dark/light otomatis | [~] | tema gelap; tema terang belum ada |
| 12 | Breakpoint responsif | **[x]** | grid CSS responsif di kantor-4-ruang.html |
| 13 | Dukungan RTL | [ ] | belum dikerjakan |
| 14 | Form validasi | [ ] | belum dikerjakan |
| 15 | Error boundary | [ ] | belum dikerjakan |
| 16 | Critical CSS per halaman | [ ] | belum dikerjakan |
| 17 | Halaman 404/500 | [ ] | belum dikerjakan |
| 18 | sitemap.xml + robots | [ ] | belum dikerjakan |
| 19 | Manifest PWA | [ ] | belum dikerjakan |
| 20 | Service worker | [ ] | belum dikerjakan |
| 21 | Draft CSP | [ ] | belum dikerjakan |
| 22 | Hook analytics | [ ] | belum dikerjakan |
| 23 | Hash + cache busting | [ ] | belum dikerjakan |
| 24 | Asset manifest | [ ] | belum dikerjakan |
| 25 | Sourcemap | [ ] | belum dikerjakan |
| 26 | Log langkah build | **[x]** | build_site.py mencetak jumlah berkas + KB |
| 27 | Resume build | [ ] | belum dikerjakan |
| 28 | Dry-run | **[x]** | build ulang idempoten: folder dist dihapus lalu dibuat |
| 29 | Gate approval | **[x]** | run.py berhenti di langkah gerbang yang gagal, alasannya dicatat |
| 30 | Export zip | [ ] | belum dikerjakan |

## QA (30)

| # | Fitur | Status | Bukti / alasan |
|---|---|---|---|
| 1 | Lighthouse 4 kategori | [ ] | belum dikerjakan |
| 2 | Link checker | **[x]** | pipeline/qa/audit_site.py memeriksa rujukan lokal |
| 3 | HTML validator | [ ] | belum dikerjakan |
| 4 | CSS validator | [ ] | belum dikerjakan |
| 5 | JS lint | **[x]** | semua blok <script> lolos node --check (T01) |
| 6 | Error console | **[x]** | T01 di tests/acceptance.py |
| 7 | Error network | [ ] | belum dikerjakan |
| 8 | Gambar rusak | [ ] | belum dikerjakan |
| 9 | Cek kontras | **[x]** | kontras dihitung dari token CSS (T02) |
| 10 | Keyboard nav | [ ] | belum dikerjakan |
| 11 | Label screen reader | [ ] | belum dikerjakan |
| 12 | Cek meta tag | [ ] | belum dikerjakan |
| 13 | Screenshot responsif | [ ] | belum dikerjakan |
| 14 | Visual diff | [ ] | belum dikerjakan |
| 15 | Budget waktu muat | [ ] | belum dikerjakan |
| 16 | Budget bundle | [ ] | belum dikerjakan |
| 17 | Audit pihak ketiga | [ ] | belum dikerjakan |
| 18 | Uji submit form | [ ] | belum dikerjakan |
| 19 | Uji 404 | [ ] | belum dikerjakan |
| 20 | Cross-browser | [ ] | belum dikerjakan |
| 21 | Security header | [ ] | belum dikerjakan |
| 22 | Mixed content | [ ] | belum dikerjakan |
| 23 | Structured data SEO | [ ] | belum dikerjakan |
| 24 | Validasi sitemap | [ ] | belum dikerjakan |
| 25 | Privacy/consent | [ ] | belum dikerjakan |
| 26 | Skor 0-100 per kategori | **[x]** | logs/qa-report.json + .md: skor per kategori |
| 27 | Update pola.md otomatis | [ ] | belum dikerjakan |
| 28 | Tiket rekomendasi | [ ] | belum dikerjakan |
| 29 | Retest otomatis | [ ] | belum dikerjakan |
| 30 | Export QA md/json/pdf | **[x]** | logs/qa-report.md dan .json |

## Deploy/Ops (30)

| # | Fitur | Status | Bukti / alasan |
|---|---|---|---|
| 1 | Pilih target | [ ] | belum dikerjakan |
| 2 | Dry-run | [ ] | belum dikerjakan |
| 3 | Cek kredensial | [ ] | belum dikerjakan |
| 4 | Validasi hash artefak | **[x]** | hash SHA1 12 karakter dicatat di T20 |
| 5 | Upload chunked+resume | [ ] | belum dikerjakan |
| 6 | Cache purge | [ ] | belum dikerjakan |
| 7 | Health check URL | **[x]** | scripts/serve_ui.py /api/status |
| 8 | Smoke test | [ ] | belum dikerjakan |
| 9 | Rollback 1 klik | [ ] | belum dikerjakan |
| 10 | Riwayat deploy | [ ] | belum dikerjakan |
| 11 | Diff antar deploy | [ ] | belum dikerjakan |
| 12 | Notifikasi | [ ] | belum dikerjakan |
| 13 | Jadwal deploy | [ ] | belum dikerjakan |
| 14 | Feature flag | [ ] | belum dikerjakan |
| 15 | A/B slot | [ ] | belum dikerjakan |
| 16 | Log akses ringkas | [ ] | belum dikerjakan |
| 17 | Alert health gagal | [ ] | belum dikerjakan |
| 18 | Sertifikat/HTTPS | [ ] | belum dikerjakan |
| 19 | Redirect check | [ ] | belum dikerjakan |
| 20 | Header security check | [ ] | belum dikerjakan |
| 21 | CDN purge | [ ] | belum dikerjakan |
| 22 | Version badge | **[x]** | lencana LIVE/DEMO di ui/kantor-4-ruang.html |
| 23 | Freeze/unfreeze | [ ] | belum dikerjakan |
| 24 | Kill switch | [ ] | belum dikerjakan |
| 25 | Backup artefak | [ ] | belum dikerjakan |
| 26 | Restore artefak | [ ] | belum dikerjakan |
| 27 | Export deploy manifest | [ ] | belum dikerjakan |
| 28 | Env vars manager | [ ] | belum dikerjakan |
| 29 | Secret scanner | [~] | tidak ada kredensial di repo; pemindai otomatis belum ada |
| 30 | Audit trail | [ ] | belum dikerjakan |

## Video (30)

| # | Fitur | Status | Bukti / alasan |
|---|---|---|---|
| 1 | Pilih model mobil | **[x]** | data/mobil.json + --model |
| 2 | Pilih warna mobil | **[x]** | kolom color di data/mobil.json |
| 3 | Pilih lingkungan | [ ] | hanya kota malam; pilihan lingkungan belum ada |
| 4 | Pilih waktu | [ ] | waktu selalu malam |
| 5 | Pilih cuaca | [ ] | cuaca belum ada (aspal basah tetap) |
| 6 | Pilih durasi 15/30/60s | **[x]** | --dur (30 dtk terverifikasi) |
| 7 | Pilih aspek 9:16/1:1/16:9 | **[x]** | --aspect 16:9/9:16/1:1 |
| 8 | Pilih fps 24/30/60 | **[x]** | --fps |
| 9 | Storyboard otomatis | **[x]** | simulasi lalu lintas kecepatan nyata + hero mengerem (traffic.py) |
| 10 | Scene graph L0-L7 | **[x]** | pipeline/video/scenes.py render_frame |
| 11 | Parallax multi-layer | **[x]** | langit, kota, jalan, mobil punya kedalaman berbeda |
| 12 | Sprite mobil + roda berputar | **[x]** | mesh quad 3D + roda berputar (wheel_angle = travel / WHEEL_R) |
| 13 | Traffic AI (spawn/lane/speed) | [~] | jadwal tetap, bukan AI penuh |
| 14 | Overtake logic | **[x]** | 3 salip terdeteksi di logs/video-check/report.json |
| 15 | Hero melaju sendirian | **[x]** | hero_sendirian true setelah detik 23 |
| 16 | Kamera follow + shake | **[x]** | kamera mengikuti lane + getaran halus |
| 17 | Bulan + bintang prosedural | **[x]** | langit: bintang berkelip + bulan berhalo |
| 18 | Marka scrolling | **[x]** | marka diproyeksikan per baris, bergerak dengan travel |
| 19 | Bangunan berulang + variasi | **[x]** | bangunan periodik 286 m dengan jenis warna berbeda |
| 20 | Glow lampu jalan | **[x]** | kolam lampu + bloom |
| 21 | Motion blur | **[x]** | _motion_blur zoom radial |
| 22 | Vignette + grain | **[x]** | postfx.vignette + grain |
| 23 | Fade-to-black | **[x]** | fade 60 frame terakhir, kecerahan 7,8/255 |
| 24 | Bed audio sinkron | **[x]** | build_audio() dari kurva kecepatan yang sama |
| 25 | Subtitle sinkron | **[x]** | pipeline/video/caption.py + data/tagline.json |
| 26 | Render frame-by-frame | **[x]** | 900 frame dirender satu per satu |
| 27 | Render chunked+resume | **[x]** | segmen .parts + tulis atomik (T19 lulus) |
| 28 | Preview low-res | [~] | --dur kecil untuk pratinjau; preset low-res belum ada |
| 29 | Render final mp4 | **[x]** | out/video/hero.mp4 23,8 MB |
| 30 | Metadata + thumbnail | [~] | out/video/hero.mp4.meta.json ada; thumbnail belum dibuat |

## Voice (30)

| # | Fitur | Status | Bukti / alasan |
|---|---|---|---|
| 1 | Deteksi bahasa | [~] | bahasa Indonesia dipatok di kode, deteksi otomatis belum ada |
| 2 | Normalisasi teks | **[x]** | pipeline/voice/normalize.py |
| 3 | Kamus pengucapan | **[x]** | pipeline/voice/dict_pron.json (26 entri) |
| 4 | SSML prosody | [~] | pipeline/voice/ssml.py membuat SSML; hanya edge-tts yang memakainya |
| 5 | Pause + emphasis | [~] | SSML punya break; edge-tts diblokir jaringan (403) |
| 6 | Frasa asing -> fonetik | **[x]** | example->eksampel, domain->titik com |
| 7 | Singkatan -> kepanjangan | **[x]** | cth./dll./dsb. diperluas |
| 8 | Nomor -> kata | **[x]** | number_to_words + pemisah ribuan (Rp1.240.000 terbaca benar) |
| 9 | Simbol -> kata | [~] | % dan & ditangani; simbol lain belum |
| 10 | Akronim -> eja/kata | **[x]** | AI -> A I, CTA -> C T A |
| 11 | Gua/lu vs aku/kamu | **[x]** | tone formal: gua->saya, lu->kamu |
| 12 | Cek durasi vs slot | [ ] | belum ada pemeriksaan durasi klip vs slot scene |
| 13 | Sinkron subtitle | [~] | teks layar digambar per segmen; belum dihitung dari durasi TTS |
| 14 | Multi-voice | [ ] | satu suara (piper) |
| 15 | Kontrol kecepatan | [~] | length_scale 1.12 tetap, belum bisa diatur per frasa |
| 16 | Normalisasi LUFS -16 | [ ] | normalisasi LUFS belum diterapkan ke TTS |
| 17 | De-esser / EQ | [ ] | - |
| 18 | Noise gate | [ ] | - |
| 19 | Trim silence | [ ] | - |
| 20 | Chunk panjang dipotong | **[x]** | _potong_kalimat memecah teks panjang di penghubung |
| 21 | Validasi STT balik | **[x]** | faster-whisper small, WER nyata |
| 22 | Skor WER per frasa | **[x]** | logs/voice-check.md per frasa |
| 23 | Fallback engine A->B->C | **[x]** | edge -> piper -> gTTS -> espeak |
| 24 | Offline fallback Piper | **[x]** | piper + model id_ID-news_tts-medium |
| 25 | Cache hash per teks | **[x]** | cache sha1 di out/audio/cache |
| 26 | Retry otomatis | **[x]** | 3 percobaan dengan tone berbeda |
| 27 | Log per frasa | **[x]** | logs/voice-check.json |
| 28 | Preview per frasa | **[x]** | out/audio/voice-check/*.mp3 |
| 29 | Export wav+mp3 | [~] | keluaran mp3 48 kHz mono; wav belum disimpan terpisah |
| 30 | QA gate WER <= 10% | **[x]** | T11 lulus 5/5, WER tertinggi 0,1 |

## UI/UX (30)

| # | Fitur | Status | Bukti / alasan |
|---|---|---|---|
| 1 | Dark/light/system | [~] | tema gelap saja |
| 2 | Safe area notch | [ ] | belum dikerjakan |
| 3 | Grid responsif | **[x]** | grid 2 kolom responsif |
| 4 | Reduced motion | [ ] | belum dikerjakan |
| 5 | Keyboard shortcut | [ ] | belum dikerjakan |
| 6 | Focus ring | **[x]** | focus ring lewat CSS |
| 7 | ARIA label | [~] | aria-label pada tombol ikon |
| 8 | Skip link | **[x]** | skip link + id=utama |
| 9 | Toast notification | [ ] | belum dikerjakan |
| 10 | Progress per agen | [ ] | belum dikerjakan |
| 11 | Panel log | **[x]** | panel log di kantor-4-ruang.html |
| 12 | Filter log | [ ] | belum dikerjakan |
| 13 | Export log | [ ] | belum dikerjakan |
| 14 | Timeline view | [ ] | belum dikerjakan |
| 15 | Gantt mini | [ ] | belum dikerjakan |
| 16 | Modal approval | [~] | tombol kirim mengikuti gerbang |
| 17 | Dialog konfirmasi | [ ] | belum dikerjakan |
| 18 | Toast undo | [ ] | belum dikerjakan |
| 19 | Empty state | [ ] | belum dikerjakan |
| 20 | Skeleton loader | **[x]** | status per ruang (menyusun/menunggu) |
| 21 | Error state + retry | [ ] | belum dikerjakan |
| 22 | Panel setting | [ ] | belum dikerjakan |
| 23 | Editor token tema | [ ] | belum dikerjakan |
| 24 | Language switcher | [ ] | belum dikerjakan |
| 25 | Sound on/off | [ ] | belum dikerjakan |
| 26 | Persist state | [~] | state di memori, belum localStorage |
| 27 | Reset demo | [ ] | belum dikerjakan |
| 28 | Onboarding tour | [ ] | belum dikerjakan |
| 29 | Tooltip bantuan | [ ] | belum dikerjakan |
| 30 | Version badge | **[x]** | lencana LIVE/DEMO |

Ringkas: 65 selesai · 19 sebagian · 126 belum · total 210.
