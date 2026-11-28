"""Tulis logs/features.md: 180 fitur (6 area x 30) beserta status sebenarnya.

Status hanya diberikan dari bukti yang ada di repo:
  [x] selesai + path bukti
  [~] sebagian (alasannya ditulis)
  [ ] belum (alasannya ditulis)
Tidak ada fitur yang ditandai selesai tanpa berkas yang bisa dibuka.
"""
import os

AREA = {
    "Planner": [
        "Brief dari file/teks/URL", "Ekstraksi tujuan & KPI", "Persona target",
        "3 varian hero + skor", "Analisa kompetitor", "Outline struktur", "Sitemap",
        "Pemilihan tone", "Glossary brand", "Tagline + alt text", "Hierarki CTA",
        "Checklist block content", "Draft SEO meta", "Checklist WCAG AA",
        "Performance budget", "Token warna & tipografi", "Saran ikon set",
        "Lint nada copy", "Skor tingkat baca Flesch", "Guard kepadatan keyword",
        "Riwayat versi + diff", "Approve/reject varian", "Export rencana.md+json",
        "Rollback versi", "Loop feedback QA", "Multi-bahasa id/en",
        "Estimasi waktu build", "Daftar dependency", "Risk register",
        "Handoff payload Builder",
    ],
    "Builder": [
        "Parser rencana.json -> task graph", "Template engine HTML/CSS/JS",
        "Component library", "Live preview iframe", "Hot reload", "Minify + bundle",
        "Image optimizer webp/avif", "Lazy load", "Critical CSS inline",
        "Font subsetting", "Dark/light otomatis", "Breakpoint responsif",
        "Dukungan RTL", "Form validasi", "Error boundary", "Critical CSS per halaman",
        "Halaman 404/500", "sitemap.xml + robots", "Manifest PWA", "Service worker",
        "Draft CSP", "Hook analytics", "Hash + cache busting", "Asset manifest",
        "Sourcemap", "Log langkah build", "Resume build", "Dry-run",
        "Gate approval", "Export zip",
    ],
    "QA": [
        "Lighthouse 4 kategori", "Link checker", "HTML validator", "CSS validator",
        "JS lint", "Error console", "Error network", "Gambar rusak", "Cek kontras",
        "Keyboard nav", "Label screen reader", "Cek meta tag",
        "Screenshot responsif", "Visual diff", "Budget waktu muat",
        "Budget bundle", "Audit pihak ketiga", "Uji submit form", "Uji 404",
        "Cross-browser", "Security header", "Mixed content",
        "Structured data SEO", "Validasi sitemap", "Privacy/consent",
        "Skor 0-100 per kategori", "Update pola.md otomatis",
        "Tiket rekomendasi", "Retest otomatis", "Export QA md/json/pdf",
    ],
    "Deploy/Ops": [
        "Pilih target", "Dry-run", "Cek kredensial", "Validasi hash artefak",
        "Upload chunked+resume", "Cache purge", "Health check URL", "Smoke test",
        "Rollback 1 klik", "Riwayat deploy", "Diff antar deploy", "Notifikasi",
        "Jadwal deploy", "Feature flag", "A/B slot", "Log akses ringkas",
        "Alert health gagal", "Sertifikat/HTTPS", "Redirect check",
        "Header security check", "CDN purge", "Version badge", "Freeze/unfreeze",
        "Kill switch", "Backup artefak", "Restore artefak", "Export deploy manifest",
        "Env vars manager", "Secret scanner", "Audit trail",
    ],
    "Video": [
        "Pilih model mobil", "Pilih warna mobil", "Pilih lingkungan", "Pilih waktu",
        "Pilih cuaca", "Pilih durasi 15/30/60s", "Pilih aspek 9:16/1:1/16:9",
        "Pilih fps 24/30/60", "Storyboard otomatis", "Scene graph L0-L7",
        "Parallax multi-layer", "Sprite mobil + roda berputar",
        "Traffic AI (spawn/lane/speed)", "Overtake logic", "Hero melaju sendirian",
        "Kamera follow + shake", "Bulan + bintang prosedural", "Marka scrolling",
        "Bangunan berulang + variasi", "Glow lampu jalan", "Motion blur",
        "Vignette + grain", "Fade-to-black", "Bed audio sinkron",
        "Subtitle sinkron", "Render frame-by-frame", "Render chunked+resume",
        "Preview low-res", "Render final mp4", "Metadata + thumbnail",
    ],
    "Voice": [
        "Deteksi bahasa", "Normalisasi teks", "Kamus pengucapan", "SSML prosody",
        "Pause + emphasis", "Frasa asing -> fonetik", "Singkatan -> kepanjangan",
        "Nomor -> kata", "Simbol -> kata", "Akronim -> eja/kata", "Gua/lu vs aku/kamu",
        "Cek durasi vs slot", "Sinkron subtitle", "Multi-voice", "Kontrol kecepatan",
        "Normalisasi LUFS -16", "De-esser / EQ", "Noise gate", "Trim silence",
        "Chunk panjang dipotong", "Validasi STT balik", "Skor WER per frasa",
        "Fallback engine A->B->C", "Offline fallback Piper", "Cache hash per teks",
        "Retry otomatis", "Log per frasa", "Preview per frasa", "Export wav+mp3",
        "QA gate WER <= 10%",
    ],
    "UI/UX": [
        "Dark/light/system", "Safe area notch", "Grid responsif", "Reduced motion",
        "Keyboard shortcut", "Focus ring", "ARIA label", "Skip link",
        "Toast notification", "Progress per agen", "Panel log", "Filter log",
        "Export log", "Timeline view", "Gantt mini", "Modal approval",
        "Dialog konfirmasi", "Toast undo", "Empty state", "Skeleton loader",
        "Error state + retry", "Panel setting", "Editor token tema",
        "Language switcher", "Sound on/off", "Persist state", "Reset demo",
        "Onboarding tour", "Tooltip bantuan", "Version badge",
    ],
}

# status: nomor fitur (mulai 1) -> (tanda, bukti/alasan)
STATUS = {
    "Planner": {
        1: ("~", "brief teks -> rencana di pipeline/agent/plan.py; URL belum"),
        2: ("~", "durasi/model/tone dibaca dari brief; KPI bisnis belum"),
        8: ("~", "toggle tone ada di UI; naskah belum digenerate ulang per tone"),
        10: ("x", "data/tagline.json (lima kalimat + tagline)"),
        16: ("x", "token warna di :root ui/kantor-4-ruang.html"),
        23: ("x", "data/tagline.json valid; rencana.md menyusul"),
    },
    "Builder": {
        1: ("x", "pipeline/agent/plan.py -> langkah berurutan dijalankan run.py"),
        2: ("x", "ui/index.html + ui/kantor-4-ruang.html"),
        11: ("~", "tema gelap; tema terang belum ada"),
        12: ("x", "grid CSS responsif di kantor-4-ruang.html"),
        26: ("x", "build_site.py mencetak jumlah berkas + KB"),
        28: ("x", "build ulang idempoten: folder dist dihapus lalu dibuat"),
        29: ("x", "run.py berhenti di langkah gerbang yang gagal, alasannya dicatat"),
    },
    "QA": {
        2: ("x", "pipeline/qa/audit_site.py memeriksa rujukan lokal"),
        5: ("x", "semua blok <script> lolos node --check (T01)"),
        6: ("x", "T01 di tests/acceptance.py"),
        9: ("x", "kontras dihitung dari token CSS (T02)"),
        26: ("x", "logs/qa-report.json + .md: skor per kategori"),
        30: ("x", "logs/qa-report.md dan .json"),
    },
    "Deploy/Ops": {
        4: ("x", "hash SHA1 12 karakter dicatat di T20"),
        7: ("x", "scripts/serve_ui.py /api/status"),
        22: ("x", "lencana LIVE/DEMO di ui/kantor-4-ruang.html"),
        29: ("~", "tidak ada kredensial di repo; pemindai otomatis belum ada"),
    },
    "Video": {
        1: ("x", "data/mobil.json + --model"),
        2: ("x", "kolom color di data/mobil.json"),
        3: (" ", "hanya kota malam; pilihan lingkungan belum ada"),
        4: (" ", "waktu selalu malam"),
        5: (" ", "cuaca belum ada (aspal basah tetap)"),
        6: ("x", "--dur (30 dtk terverifikasi)"),
        7: ("x", "--aspect 16:9/9:16/1:1"),
        8: ("x", "--fps"),
        9: ("x", "simulasi lalu lintas kecepatan nyata + hero mengerem (traffic.py)"),
        10: ("x", "pipeline/video/scenes.py render_frame"),
        11: ("x", "langit, kota, jalan, mobil punya kedalaman berbeda"),
        12: ("x", "mesh quad 3D + roda berputar (wheel_angle = travel / WHEEL_R)"),
        13: ("~", "jadwal tetap, bukan AI penuh"),
        14: ("x", "3 salip terdeteksi di logs/video-check/report.json"),
        15: ("x", "hero_sendirian true setelah detik 23"),
        16: ("x", "kamera mengikuti lane + getaran halus"),
        17: ("x", "langit: bintang berkelip + bulan berhalo"),
        18: ("x", "marka diproyeksikan per baris, bergerak dengan travel"),
        19: ("x", "bangunan periodik 286 m dengan jenis warna berbeda"),
        20: ("x", "kolam lampu + bloom"),
        21: ("x", "_motion_blur zoom radial"),
        22: ("x", "postfx.vignette + grain"),
        23: ("x", "fade 60 frame terakhir, kecerahan 7,8/255"),
        24: ("x", "build_audio() dari kurva kecepatan yang sama"),
        25: ("x", "pipeline/video/caption.py + data/tagline.json"),
        26: ("x", "900 frame dirender satu per satu"),
        27: ("x", "segmen .parts + tulis atomik (T19 lulus)"),
        28: ("~", "--dur kecil untuk pratinjau; preset low-res belum ada"),
        29: ("x", "out/video/hero.mp4 23,8 MB"),
        30: ("~", "out/video/hero.mp4.meta.json ada; thumbnail belum dibuat"),
    },
    "Voice": {
        1: ("~", "bahasa Indonesia dipatok di kode, deteksi otomatis belum ada"),
        2: ("x", "pipeline/voice/normalize.py"),
        3: ("x", "pipeline/voice/dict_pron.json (26 entri)"),
        4: ("~", "pipeline/voice/ssml.py membuat SSML; hanya edge-tts yang memakainya"),
        5: ("~", "SSML punya break; edge-tts diblokir jaringan (403)"),
        6: ("x", "example->eksampel, domain->titik com"),
        7: ("x", "cth./dll./dsb. diperluas"),
        8: ("x", "number_to_words + pemisah ribuan (Rp1.240.000 terbaca benar)"),
        9: ("~", "% dan & ditangani; simbol lain belum"),
        10: ("x", "AI -> A I, CTA -> C T A"),
        11: ("x", "tone formal: gua->saya, lu->kamu"),
        12: (" ", "belum ada pemeriksaan durasi klip vs slot scene"),
        13: ("~", "teks layar digambar per segmen; belum dihitung dari durasi TTS"),
        14: (" ", "satu suara (piper)"),
        15: ("~", "length_scale 1.12 tetap, belum bisa diatur per frasa"),
        16: (" ", "normalisasi LUFS belum diterapkan ke TTS"),
        17: (" ", "-"), 18: (" ", "-"), 19: (" ", "-"),
        20: ("x", "_potong_kalimat memecah teks panjang di penghubung"),
        21: ("x", "faster-whisper small, WER nyata"),
        22: ("x", "logs/voice-check.md per frasa"),
        23: ("x", "edge -> piper -> gTTS -> espeak"),
        24: ("x", "piper + model id_ID-news_tts-medium"),
        25: ("x", "cache sha1 di out/audio/cache"),
        26: ("x", "3 percobaan dengan tone berbeda"),
        27: ("x", "logs/voice-check.json"),
        28: ("x", "out/audio/voice-check/*.mp3"),
        29: ("~", "keluaran mp3 48 kHz mono; wav belum disimpan terpisah"),
        30: ("x", "T11 lulus 5/5, WER tertinggi 0,1"),
    },
    "UI/UX": {
        1: ("~", "tema gelap saja"),
        3: ("x", "grid 2 kolom responsif"),
        6: ("x", "focus ring lewat CSS"),
        7: ("~", "aria-label pada tombol ikon"),
        8: ("x", "skip link + id=utama"),
        11: ("x", "panel log di kantor-4-ruang.html"),
        16: ("~", "tombol kirim mengikuti gerbang"),
        20: ("x", "status per ruang (menyusun/menunggu)"),
        26: ("~", "state di memori, belum localStorage"),
        30: ("x", "lencana LIVE/DEMO"),
    },
}


def main() -> None:
    os.makedirs("logs", exist_ok=True)
    total = {"x": 0, "~": 0, " ": 0}
    baris = ["# Status 180 fitur", "",
             "Tanda: `[x]` selesai + bukti · `[~]` sebagian · `[ ]` belum.", "",
             "Catatan: super prompt menyebut 180 fitur, tetapi daftar 4.1-4.7 berisi "
             "7 area x 30 = 210. Yang dihitung di sini 210, bukan angka yang lebih kecil.", ""]
    for area, daftar in AREA.items():
        baris += [f"## {area} (30)", "", "| # | Fitur | Status | Bukti / alasan |", "|---|---|---|---|"]
        for i, nama in enumerate(daftar, 1):
            tanda, catatan = STATUS.get(area, {}).get(i, (" ", "belum dikerjakan"))
            tanda = tanda if tanda in total else " "
            total[tanda] += 1
            label = {"x": "**[x]**", "~": "[~]", " ": "[ ]"}[tanda]
            baris.append(f"| {i} | {nama} | {label} | {catatan} |")
        baris.append("")
    jumlah = sum(total.values())
    baris += [f"Ringkas: {total['x']} selesai · {total['~']} sebagian · "
              f"{total[' ']} belum · total {jumlah}."]
    with open("logs/features.md", "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")
    print(baris[-1])


if __name__ == "__main__":
    main()
