#!/usr/bin/env bash
# Deploy backend studio ke Fly.io dalam satu perintah.
#
#   FLY_API_TOKEN=... ./scripts/deploy-fly.sh [nama-app]
#
# Idempoten: app, volume, dan secret yang sudah ada tidak dibuat ulang.
# Image diambil dari GHCR (sudah dibangun workflow `Image backend`), jadi tidak
# ada build di sisi Fly yang bisa menggantung.
set -uo pipefail

APP="${1:-${FLY_APP:-ai-agent-engginer-api}}"
REGION="${FLY_REGION:-sin}"
VOLUME="${FLY_VOLUME:-studio_data}"
IMAGE="${FLY_IMAGE:-ghcr.io/alif121727/ai-agent-engginer:latest}"
SITE="${STUDIO_SITE:-https://alif121727.github.io}"

# FLY_BIN menang; kalau tidak, cari di PATH lalu di tempat biner proyek ini
# biasanya disimpan (sandbox/WSL sering tidak memasang flyctl ke PATH).
FLY="${FLY_BIN:-}"
if [ -z "$FLY" ]; then
  FLY="$(command -v flyctl || command -v fly || true)"
fi
if [ -z "$FLY" ]; then
  for kandidat in \
    "$(dirname "${BASH_SOURCE[0]}")/../web-agen-studio/tools/bin/flyctl" \
    "/workspace/project/web-agen-studio/tools/bin/flyctl" \
    "/workspace/tools/bin/flyctl" \
    "$HOME/.fly/bin/flyctl"; do
    [ -x "$kandidat" ] && FLY="$kandidat" && break
  done
fi
if [ -z "$FLY" ]; then
  echo "flyctl tidak ditemukan. Pasang dulu: https://fly.io/docs/flyctl/install/" >&2
  echo "atau tunjuk langsung: FLY_BIN=/path/ke/flyctl ./scripts/deploy-fly.sh" >&2
  exit 1
fi
# `fly auth login` sudah menyimpan sesi di ~/.fly/config.yml, jadi token tidak
# wajib. Tanpa token DAN tanpa sesi, deploy pasti gagal — baru hentikan di sini.
if [ -z "${FLY_API_TOKEN:-}" ]; then
  if ! SESI="$("$FLY" auth whoami 2>/dev/null)" || [ -z "$SESI" ]; then
    echo "Belum login ke Fly. Jalankan: fly auth login" >&2
    echo "(atau set FLY_API_TOKEN untuk CI)" >&2
    exit 1
  fi
  echo "login sebagai: $SESI"
fi

say() { printf '\n== %s\n' "$*"; }

say "app: $APP (region $REGION)"
if ! "$FLY" apps list 2>/dev/null | awk '{print $1}' | grep -qx "$APP"; then
  "$FLY" apps create "$APP" || { echo "gagal membuat app (nama mungkin sudah dipakai)" >&2; exit 1; }
else
  echo "app sudah ada, dilewati"
fi

say "volume $VOLUME"
# Tabel `volumes list` memakai kotak + header, jadi `awk '{print $1}'` tidak
# pernah cocok dan skrip mencoba membuat volume kedua (kena kuota 20 GB).
# `--json` memberi nama yang bisa dicocokkan langsung.
if ! "$FLY" volumes list -a "$APP" --json 2>/dev/null | grep -q "\"name\": *\"$VOLUME\""; then
  "$FLY" volumes create "$VOLUME" --size 10 --region "$REGION" -a "$APP" --yes || exit 1
else
  echo "volume sudah ada, dilewati"
fi

say "secret"
SECRETS="$("$FLY" secrets list -a "$APP" 2>/dev/null | awk '{print $1}')"
if ! printf '%s\n' "$SECRETS" | grep -qx SESSION_SECRET; then
  "$FLY" secrets set SESSION_SECRET="$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')" -a "$APP" --stage
fi
if ! printf '%s\n' "$SECRETS" | grep -qx APP_URL; then
  "$FLY" secrets set APP_URL="https://$APP.fly.dev" -a "$APP" --stage
fi
if ! printf '%s\n' "$SECRETS" | grep -qx CORS_ORIGINS; then
  "$FLY" secrets set "CORS_ORIGINS=$SITE,https://agent-studio-ai.netlify.app" -a "$APP" --stage
fi

say "deploy image $IMAGE"
"$FLY" deploy --image "$IMAGE" --ha=false -a "$APP" --yes || exit 1

say "menunggu health"
for i in $(seq 1 30); do
  sleep 10
  KODE="$(curl -s -o /tmp/deploy-fly-health.json -m 10 -w '%{http_code}' "https://$APP.fly.dev/api/health" 2>/dev/null || echo 000)"
  BODY="$(tr -d '\n' </tmp/deploy-fly-health.json 2>/dev/null | head -c 300)"
  if [ "$KODE" = "200" ] && printf '%s' "$BODY" | grep -q '"ok":true'; then
    echo "$BODY"
    break
  fi
  echo "  percobaan $i/30: HTTP $KODE ${BODY:-belum menjawab}"
  # 404 dengan halaman gaya http.server berarti app ini menyajikan aplikasi
  # lain (galeri Python) — deploy image API harus menimpa app yang sama.
  if printf '%s' "$BODY" | grep -qi "file not found"; then
    echo "app $APP menjalankan aplikasi lain; deploy image ini akan menimpanya." >&2
  fi
done

# Deploy baru sah bila SHA cocok dan UI ikut hidup. Tanpa langkah ini,
# "deploy sukses" hanya berarti ada sesuatu yang menjawab di URL itu.
say "verifikasi akhir"
bash "$(dirname "${BASH_SOURCE[0]}")/verify-fly.sh" "$APP" || {
  echo "verifikasi gagal. Periksa: $FLY logs -a $APP" >&2
  exit 1
}

echo
echo "Buka $SITE/ai-agent-engginer/?backend=https://$APP.fly.dev sekali,"
echo "lalu daftar akun admin pertama di https://$APP.fly.dev/"
say "selesai: https://$APP.fly.dev"
