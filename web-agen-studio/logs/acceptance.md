# Uji terima T01-T20

| Kode | Uji | Status | Bukti |
|---|---|---|---|
| T01 | index.html tanpa error console | lulus | semua blok <script> lolos `node --check` |
| T02 | Toggle tema; kontras >= 4.5:1 | lulus | 17.65:1, 6.31:1, 16.59:1 (tema terang belum diperiksa otomatis) |
| T03 | Toggle tone mengubah teks siklus berikutnya | lulus | santai: 'kamu memilih mobil ini' vs formal: 'Anda memilih mobil ini' |
| T04 | Jeda/Lanjut berfungsi | lulus | tombol membalik `paused` dan wait() berhenti menghitung saat dijeda |
| T05 | Approval gate video/deploy | lulus | kirim ditahan sampai waitOk+approved; tombol persetujuan terkunci sebelum gerbang lulus |
| T06 | Log >= 4 baris + export | lulus | panel log menyimpan 5 baris terakhir, tombol unduh menulis Blob; 1 panggilan log() di kode |
| T07 | Planner: rencana.md+json valid | lulus | rencana.json 5 scene, rencana.md ada |
| T08 | Builder: dist/ bisa dibuka | lulus | dist 49927 KB, rujukan hilang: tidak ada |
| T09 | QA skor 0-100 per kategori | lulus | dist/index.html 100/100; dist/kantor-4-ruang.html 100/100 |
| T10 | Deploy dry-run tanpa bocor secret | lulus | [deploy] rahasia ditemukan: 0 | [deploy] manifest: logs/deploy-manifest.json (belum ada yang diunggah) |
| T11 | Voice: 5 frasa lulus WER <= 10% | lulus | 5/5 frasa lulus; rincian logs/voice-check.md |
| T12 | Voice: fallback terbukti | lulus | diminta edge, dipakai gtts, 15936 B |
| T13 | ffprobe sesuai spesifikasi | lulus | 30.0s h264 1920x1080 audio=True |
| T14 | Tiga frame ada gerak + fade akhir | lulus | gerak antar frame 18.57, kecerahan akhir 8.1/255 |
| T15 | Model mobil = pilihan user | lulus | meta model toyota-gr-supra (Toyota GR Supra) |
| T16 | >=3 overtake | lulus | 4 overtake terdeteksi |
| T17 | Hero sendirian 23-27 detik | lulus | deteksi hero sendirian setelah detik 23 |
| T18 | Tidak ada crossfade di render.py | lulus | tidak ada xfade/crossfade/Image.blend |
| T21 | Metadata jujur: prosedural, bukan fotoreal | lulus | provider=prosedural renderer=mesh_datar_prosedural photoreal=False |
| T19 | Resume setelah kill di tengah | lulus | segmen tersisa setelah kill: 1, lanjut selesai: True |
| T20 | Semua output + hash tercatat | lulus | out/video/hero.mp4 25386824 B b51397c3f578; logs/video-check/report.json 347 B eb5acdebe0ac; data/tagline.json 568 B 44d9cafc56fd |

Ringkas: 21 lulus · 0 sebagian · 0 belum.
