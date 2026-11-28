#!/usr/bin/env bash
# Pulihkan Piper TTS setelah container/sandbox reset.
#
# Kenapa ada: `scripts/ensure-tools.sh` hanya memulihkan ffmpeg/ffprobe. Piper
# dipasang di image Docker (`/opt/piper`), tapi sandbox kerja me-reset PATH dan
# paket setiap restart, jadi `piper` hilang. Akibatnya narasi tidak bisa
# dirender ulang dan gerbang QA `narasi-ada` menolak setiap job — kegagalan
# lingkungan yang menyamar sebagai bug pipeline.
#
# Bisa di-source (meng-export PATH) atau dijalankan langsung. Idempoten: kalau
# piper dan modelnya sudah ada, tidak ada unduhan.
set -uo pipefail

TOOLS="${TOOLS_DIR:-/workspace/tools}"
VENV="$TOOLS/venv"
PIPER="$VENV/bin/piper"
MODEL_DIR="${PIPER_MODEL_DIR:-$TOOLS/piper-voices}"
MODEL_NAME="${PIPER_MODEL_NAME:-id_ID-news_tts-medium}"
MODEL="$MODEL_DIR/$MODEL_NAME.onnx"
MODEL_JSON="$MODEL_DIR/$MODEL_NAME.onnx.json"
BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/id/id_ID/news_tts/medium"

# Suara wajib Bahasa Indonesia. Voice Inggris akan terbaca sebagai "suara
# salah", yang dilarang brief proyek ini — jangan ganti nama modelnya.

export PATH="$VENV/bin:$PATH"

if command -v piper >/dev/null 2>&1 && [ -f "$MODEL" ] && [ -f "$MODEL_JSON" ]; then
  echo "[piper] sudah tersedia: $(command -v piper) | model: $MODEL"
  return 0 2>/dev/null || exit 0
fi

mkdir -p "$VENV" "$MODEL_DIR"

if [ ! -x "$PIPER" ]; then
  echo "[piper] memasang piper-tts ke $VENV ..."
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install --no-cache-dir -U pip >/dev/null
  "$VENV/bin/pip" install --no-cache-dir "piper-tts==1.8.0"
fi

unduh() {
  local url="$1" out="$2"
  [ -f "$out" ] && return 0
  echo "[piper] mengunduh $(basename "$out") ..."
  curl -fL --retry 3 --retry-delay 2 --connect-timeout 15 --max-time 420 -o "$out" "$url"
}

# Model 63 MB ini biasanya sudah ada di repo tapi gitignored. Pakai yang lokal
# dulu supaya pemulihan tidak bergantung pada internet.
for kandidat in "/workspace/project/assets/tts/$MODEL_NAME.onnx" "assets/tts/$MODEL_NAME.onnx"; do
  if [ ! -f "$MODEL" ] && [ -f "$kandidat" ]; then
    echo "[piper] memakai model lokal: $kandidat"
    ln -sf "$(cd "$(dirname "$kandidat")" && pwd)/$(basename "$kandidat")" "$MODEL"
    [ -f "$kandidat.json" ] && ln -sf "$kandidat.json" "$MODEL_JSON"
  fi
done

unduh "$BASE/$MODEL_NAME.onnx" "$MODEL"
unduh "$BASE/$MODEL_NAME.onnx.json" "$MODEL_JSON"

export PIPER_BIN="$(command -v piper || echo "$PIPER")"
export PIPER_MODEL="$MODEL"

if [ -x "$PIPER" ] && [ -f "$MODEL" ]; then
  echo "[piper] siap: $PIPER | model: $MODEL"
else
  echo "[piper] GAGAL: piper atau model tidak lengkap" >&2
  exit 1
fi
