#!/usr/bin/env bash
# Pembungkus tipis: alat dan lokasinya dipulihkan dulu, baru preflight dijalankan.
# `bash scripts/preflight.sh` tetap bekerja seperti biasa; logikanya ada di
# scripts/preflight.ts supaya bisa diuji lewat `npm test`.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
source scripts/ensure-tools.sh >/dev/null 2>&1 || bash scripts/ensure-tools.sh >/dev/null 2>&1
exec node --experimental-strip-types scripts/preflight.ts "$@"
