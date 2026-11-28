#!/usr/bin/env bash
# Pastikan `ffmpeg` DAN `ffprobe` ada di PATH.
#
# Kenapa ada: image sandbox kadang hanya punya salah satunya, atau tidak sama
# sekali. Tanpa ffprobe, empat test audio gagal dengan pesan "berkas mesin
# tidak terbaca sebagai audio" — kegagalan lingkungan yang menyamar sebagai bug
# kode dan menghabiskan waktu debugging.
#
# Pemakaian: `source scripts/ensure-tools.sh` (meng-export PATH) atau jalankan
# langsung untuk sekadar memeriksa.
set -uo pipefail

# Biner statis proyek ini tinggal di tools/bin (repo) dan /workspace/tools/bin
# (sandbox). Keduanya dulu tidak pernah dicari, sehingga skrip ini melaporkan
# "ffmpeg belum lengkap" padahal binernya ada di disk.
akar="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for dir in "$akar/tools/bin" /workspace/tools/bin /usr/local/bin "$HOME/.local/bin"; do
  [ -d "$dir" ] && case ":$PATH:" in *":$dir:"*) ;; *) PATH="$dir:$PATH" ;; esac
done
export PATH

have_both() { command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1; }

# Piper tinggal di venv terpisah; menaruhnya di PATH akan menutupi `python3`
# sistem dengan python venv yang tidak punya pytest. Jadi dipakai lewat
# PIPER_BIN, bukan lewat PATH.
for kandidat in "${PIPER_BIN:-}" "$akar/tools/venv/bin/piper" /workspace/tools/venv/bin/piper \
                "$HOME/.local/bin/piper" /opt/piper/bin/piper; do
  if [ -n "$kandidat" ] && [ -x "$kandidat" ]; then export PIPER_BIN="$kandidat"; break; fi
done

piper_ada() { [ -n "${PIPER_BIN:-}" ] && [ -x "${PIPER_BIN}" ]; }
piper_text() { [ -n "${PIPER_BIN:-}" ] && printf '%s' "$PIPER_BIN" || printf 'tidak ada'; }

if have_both && piper_ada; then
  echo "[tools] ffmpeg + ffprobe + piper sudah tersedia: $(command -v ffmpeg) | $(piper_text)"
  return 0 2>/dev/null || exit 0
fi
if have_both; then
  echo "[tools] ffmpeg + ffprobe sudah tersedia: $(command -v ffmpeg)"
  source "$(dirname "${BASH_SOURCE[0]}")/ensure-piper.sh"
  return 0 2>/dev/null || exit 0
fi

bin="$HOME/.local/bin"
mkdir -p "$bin"

# static-ffmpeg menyediakan ffmpeg dan ffprobe berdampingan.
if python3 -c "import static_ffmpeg" >/dev/null 2>&1; then
  pair=$(python3 -c "
from static_ffmpeg import run
print('\n'.join(run.get_or_fetch_platform_executables_else_raise()))
" 2>/dev/null)
  src_ffmpeg=$(printf '%s\n' "$pair" | sed -n 1p)
  src_ffprobe=$(printf '%s\n' "$pair" | sed -n 2p)
  [ -x "$src_ffmpeg" ] && ln -sf "$src_ffmpeg" "$bin/ffmpeg"
  [ -x "$src_ffprobe" ] && ln -sf "$src_ffprobe" "$bin/ffprobe"
fi

# Cadangan: imageio-ffmpeg hanya membawa ffmpeg, jadi ffprobe tetap bisa
# dipanggil lewat antarmuka `-i`-nya (dipakai `src/render/ffmpeg.ts`).
if ! command -v ffmpeg >/dev/null 2>&1 && python3 -c "import imageio_ffmpeg" >/dev/null 2>&1; then
  ln -sf "$(python3 -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" "$bin/ffmpeg"
fi

export PATH="$bin:$PATH"

if have_both; then
  echo "[tools] siap: $(command -v ffmpeg) | $(command -v ffprobe)"
  # Piper ikut dipulihkan: tanpanya narasi senyap dan gerbang QA menolak render.
  source "$(dirname "${BASH_SOURCE[0]}")/ensure-piper.sh"
else
  echo "[tools] PERINGATAN: ffmpeg/ffprobe belum lengkap. Jalankan:" >&2
  echo "        pip install -r requirements-dev.txt" >&2
  exit 1
fi

# Reset sandbox juga menghapus paket Python (pytest, numpy, cv2). Gejalanya
# menyesatkan: `scripts/check.sh` berhenti dengan "No module named pytest"
# padahal kode tidak berubah, jadi peringatannya ditulis di sini — tidak
# memblokir, karena hanya gerbang Python yang membutuhkannya.
if ! python3 -c "import pytest" >/dev/null 2>&1; then
  echo "[tools] PERINGATAN: pytest belum terpasang. Jalankan:" >&2
  echo "        pip install -r requirements-dev.txt" >&2
fi
