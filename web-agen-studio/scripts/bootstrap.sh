#!/usr/bin/env bash
# Pasang ulang dependensi render setelah container di-reset. Idempoten:
# kalau semuanya sudah ada, skrip ini tidak mengunduh apa pun dan langsung
# selesai dalam hitungan milidetik.
#
# Kenapa ada: sandbox kerja ini kehilangan paket apt dan `~/.local/bin` setiap
# kali container di-reset. Tanpa skrip ini, `piper` hilang -> narasi senyap ->
# gerbang QA `narasi-ada` menolak render, dan penyebabnya tidak kelihatan dari
# log render.
#
# Yang dijaga:
#   ffmpeg   -> dicari di /workspace/tools/bin (biner asli, tidak perlu apt)
#   piper    -> venv sendiri di /workspace/tools/venv (bukan ~/.local, supaya
#               tidak hilang saat home di-reset dan tidak bentrok dengan paket
#               sistem)
#   model    -> id_ID-news_tts-medium.onnx, voice Bahasa Indonesia. JANGAN pakai
#               voice Inggris: proyek ini berbahasa Indonesia dan voice Inggris
#               adalah "suara salah" yang dilarang di brief.
set -euo pipefail

TOOLS="${TOOLS:-/workspace/tools}"
VENV="$TOOLS/venv"
MODEL_DIR="$TOOLS/piper-voices"
VOICE="${PIPER_VOICE:-id_ID-news_tts-medium}"
MODEL="$MODEL_DIR/$VOICE.onnx"
MODEL_JSON="$MODEL.json"
LOKAL="/workspace/project/assets/tts/$VOICE.onnx"
BASE_URL="https://huggingface.co/rhasspy/piper-voices/resolve/main/id/id_ID/news_tts/medium"

mkdir -p "$VENV" "$MODEL_DIR" "$TOOLS/bin"

if ! command -v ffmpeg >/dev/null 2>&1; then
  export PATH="$TOOLS/bin:$PATH"
fi
command -v ffmpeg >/dev/null 2>&1 || {
  echo "FATAL: ffmpeg tidak ditemukan di PATH maupun $TOOLS/bin" >&2
  echo "       salin biner statis ke $TOOLS/bin/ atau pasang paket ffmpeg." >&2
  exit 1
}

if [ ! -x "$VENV/bin/piper" ]; then
  echo "[bootstrap] memasang piper-tts ke $VENV"
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install --no-cache-dir -U pip >/dev/null
  "$VENV/bin/pip" install --no-cache-dir piper-tts
fi

if [ ! -f "$MODEL" ]; then
  if [ -f "$LOKAL" ]; then
    echo "[bootstrap] memakai model yang sudah ada: $LOKAL"
    ln -sf "$LOKAL" "$MODEL"
    [ -f "$LOKAL.json" ] && ln -sf "$LOKAL.json" "$MODEL_JSON"
  else
    echo "[bootstrap] mengunduh model $VOICE (~63 MB)"
    curl -fL --retry 3 -o "$MODEL" "$BASE_URL/$VOICE.onnx"
    curl -fL --retry 3 -o "$MODEL_JSON" "$BASE_URL/$VOICE.onnx.json"
  fi
fi

[ -f "$MODEL_JSON" ] || echo "PERINGATAN: $MODEL_JSON tidak ada; piper akan menolak model" >&2

"$VENV/bin/piper" --help >/dev/null 2>&1 || {
  echo "FATAL: piper terpasang tapi tidak bisa dijalankan" >&2
  exit 1
}

ffmpeg -version 2>/dev/null | head -1
echo "piper OK: $VENV/bin/piper"
echo "model OK: $MODEL"
cat > "$TOOLS/env.sh" <<EOF
# Dibuat oleh bootstrap.sh; sumber ini untuk memakai alat hasil bootstrap:
#   source /workspace/tools/env.sh
# Venv ditaruh PALING BELAKANG: ia hanya berisi piper-tts, jadi kalau di depan
# `python3` menunjuk ke venv tanpa pytest dan gerbang tes gagal palsu.
export PATH="$TOOLS/bin:\$PATH:$VENV/bin"
export PIPER_BIN="$VENV/bin/piper"
export PIPER_MODEL="$MODEL"
EOF
echo "env OK: $TOOLS/env.sh"
