#!/usr/bin/env bash
# Verifikasi layanan Fly yang SEDANG berjalan. Tidak butuh FLY_API_TOKEN —
# hanya HTTP — sehingga bisa dijalankan siapa pun setelah deploy.
#
#   ./scripts/verify-fly.sh [app]        # bawaan: ai-agent-engginer
#
# Keluar 0 hanya bila SEMUA benar:
#   1. GET /api/health -> 200 dan `"ok":true`
#   2. `version` cocok dengan HEAD repo (kecuali --tanpa-sha)
#   3. GET /           -> 200 dan berupa halaman studio
#
# Kode keluar 3 dipakai khusus untuk kasus "yang menjawab bukan aplikasi kita"
# (health 404) sebab itu penyebab paling sering: ada fly.toml lain dengan nama
# app yang sama.
set -uo pipefail

APP="${1:-${FLY_APP:-ai-agent-engginer-api}}"
# VERIFY_BASE dipakai untuk menguji skrip ini terhadap container lokal.
BASE="${VERIFY_BASE:-https://$APP.fly.dev}"
CEK_SHA=1
for arg in "$@"; do [ "$arg" = "--tanpa-sha" ] && CEK_SHA=0; done

gagal=0
note() { printf '%-8s %s\n' "$1" "$2"; }

kode=$(curl -s -o /tmp/verify-fly-health.json -m 15 -w '%{http_code}' "$BASE/api/health" || echo 000)
isi=$(cat /tmp/verify-fly-health.json 2>/dev/null | tr -d '\n' | head -c 300)

if [ "$kode" != "200" ]; then
  if printf '%s' "$isi" | grep -qi "file not found\|http.server"; then
    note "GAGAL" "health HTTP $kode, dan yang menjawab bukan API kita:"
    echo "         $BASE menyajikan aplikasi lain (galeri Python) pada app yang sama."
    echo "         Deploy image API ke app ini: ./scripts/deploy-fly.sh $APP"
    exit 3
  fi
  note "GAGAL" "health HTTP $kode — $isi"
  exit 1
fi

if ! printf '%s' "$isi" | grep -q '"ok":true'; then
  note "GAGAL" "health 200 tapi bukan jawaban sehat: $isi"
  exit 1
fi
note "OK" "health: $isi"

versi=$(printf '%s' "$isi" | sed -n 's/.*"version":"\([^"]*\)".*/\1/p')
if [ "$CEK_SHA" = "1" ]; then
  head_sha=$(git rev-parse HEAD 2>/dev/null | head -c 40)
  if [ -z "$head_sha" ]; then
    note "LEWATI" "sha lokal tidak terbaca (bukan repo git)"
  elif [ "$versi" = "dev" ] || [ -z "$versi" ]; then
    note "LEWATI" "image tidak membawa GIT_SHA (versi '${versi:-kosong}')"
  elif [ "${head_sha:0:${#versi}}" = "$versi" ] || [ "${versi:0:7}" = "${head_sha:0:7}" ]; then
    note "OK" "versi: $versi = HEAD"
  elif git merge-base --is-ancestor "$versi" "$head_sha" 2>/dev/null; then
    # Image dibangun saat HEAD masih di commit itu. Commit setelahnya sering
    # hanya dokumentasi/skrip/memori, jadi yang menentukan: apakah ada berkas
    # yang ikut ke dalam image yang berubah?
    runtime=$(git diff --name-only "$versi..$head_sha" 2>/dev/null \
      | grep -E '^(src/|studio/|public/|assets/|Dockerfile|package(-lock)?\.json|tsconfig\.json|scripts/build-studio\.ts)' | head -5)
    if [ -z "$runtime" ]; then
      note "OK" "versi: ${versi:0:7} (nenek moyang HEAD; selisih hanya non-runtime)"
    else
      note "GAGAL" "versi live ${versi:0:7} tertinggal; berkas runtime berubah: $(echo $runtime | tr '\n' ' ')"
      echo "         bangun ulang image (workflow image.yml) lalu deploy lagi."
      gagal=1
    fi
  else
    note "GAGAL" "versi live $versi tidak dikenal di repo lokal (HEAD ${head_sha:0:7})"
    gagal=1
  fi
fi

halaman=$(curl -s -m 15 -o /tmp/verify-fly-index.html -w '%{http_code}' "$BASE/" || echo 000)
if [ "$halaman" != "200" ]; then
  note "GAGAL" "halaman utama HTTP $halaman"
  gagal=1
elif grep -qi "<title>" /tmp/verify-fly-index.html; then
  judul=$(sed -n 's:.*<title>\(.*\)</title>.*:\1:p' /tmp/verify-fly-index.html | head -1)
  note "OK" "UI: $judul"
else
  note "GAGAL" "halaman utama bukan HTML studio"
  gagal=1
fi

[ "$gagal" = "0" ] && echo "== $BASE siap dipakai" || echo "== $BASE BELUM siap"
exit "$gagal"
