import path from 'node:path';
import fs from 'node:fs';
import os from 'node:os';

/**
 * Loads `.env` from the project root once. Node does not read it on its own,
 * and both entrypoints (api, worker) rely on it for PORT/DB_PATH/API keys.
 * Real environment variables always win over the file.
 */
const root = path.resolve(new URL('../..', import.meta.url).pathname);
const file = path.join(root, '.env');

try {
  process.loadEnvFile(file);
} catch {
  // No .env is a valid setup: everything falls back to defaults or real env vars.
}

/**
 * Sandbox ini me-reset PATH (dan paket apt) setiap container restart, sehingga
 * `ffmpeg` hilang dari PATH padahal binernya masih ada di disk. Tanpa ffmpeg
 * render tidak bisa jalan dan UI jatuh ke mode demo tanpa penjelasan.
 * Semua kode memanggil `spawnSync('ffmpeg')`, jadi cukup perbaiki PATH di sini
 * sekali agar API dan worker sama-sama menemukannya.
 */
/**
 * Direktori biner. Venv Piper SENGAJA tidak dimasukkan ke PATH: venv itu hanya
 * berisi piper-tts, sehingga menaruhnya lebih depan membuat `python3` menunjuk
 * ke venv tanpa pytest dan gerbang tes gagal. Piper dikenali lewat `PIPER_BIN`.
 */
const toolDirs = [
  path.join(root, 'tools', 'bin'),
  '/workspace/tools/bin',
  '/usr/local/bin',
  '/opt/piper/bin',
  path.join(os.homedir(), '.local', 'bin'),
];

const PIPER_BIN_CANDIDATES = [
  process.env.PIPER_BIN ?? '',
  path.join(root, 'tools', 'venv', 'bin', 'piper'),
  '/workspace/tools/venv/bin/piper',
  path.join(os.homedir(), '.local', 'bin', 'piper'),
  '/opt/piper/bin/piper',
];

/**
 * `ffprobe` wajib ikut dicari, bukan hanya `ffmpeg`. Sandbox kadang hanya punya
 * `ffmpeg`; `ffprobe` lalu gagal dan pemeriksaan audio melaporkan "berkas tidak
 * terbaca sebagai audio" — kegagalan lingkungan yang menyamar sebagai bug kode.
 */
const hasTool = (name: string) =>
  (process.env.PATH ?? '')
    .split(path.delimiter)
    .some((dir) => {
      try {
        fs.accessSync(path.join(dir, name), fs.constants.X_OK);
        return true;
      } catch {
        return false;
      }
    });

/**
 * Piper ikut dicari, bukan hanya ffmpeg. `scripts/ensure-tools.sh` memasangnya
 * di `/workspace/tools/venv/bin` setelah reset sandbox; kalau direktori itu
 * tidak masuk PATH, `spawnSync('piper')` gagal dan narasi senyap padahal
 * binernya ada.
 */
const PIPER_MODEL_CANDIDATES = [
  process.env.PIPER_MODEL ?? '',
  path.join(root, 'assets', 'tts', 'id_ID-news_tts-medium.onnx'),
  '/workspace/tools/piper-voices/id_ID-news_tts-medium.onnx',
];

for (const dir of toolDirs) {
  try {
    fs.accessSync(dir, fs.constants.R_OK);
  } catch {
    continue;
  }
  if (dir !== path.join(os.homedir(), '.local', 'bin')) {
    const parts = (process.env.PATH ?? '').split(path.delimiter);
    if (!parts.includes(dir)) process.env.PATH = `${dir}${path.delimiter}${process.env.PATH ?? ''}`;
  }
}

if (!process.env.PIPER_BIN) {
  const bin = PIPER_BIN_CANDIDATES.find((file) => file && fs.existsSync(file));
  if (bin) process.env.PIPER_BIN = bin;
}

if (!process.env.PIPER_MODEL) {
  const model = PIPER_MODEL_CANDIDATES.find((file) => file && fs.existsSync(file));
  if (model) process.env.PIPER_MODEL = model;
}

const missing = ['ffmpeg', 'ffprobe'].filter((name) => !hasTool(name));

if (missing.length > 0) {
  const found = toolDirs.find((dir) => {
    try {
      return missing.every((name) => {
        fs.accessSync(path.join(dir, name), fs.constants.X_OK);
        return true;
      });
    } catch {
      return false;
    }
  });
  if (found) {
    process.env.PATH = `${found}${path.delimiter}${process.env.PATH ?? ''}`;
  }
}
