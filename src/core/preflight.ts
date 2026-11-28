import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { paths, readJson, writeJsonAtomic } from './fsx.ts';
import './env.ts';

/**
 * Pemeriksaan sebelum memanggil layanan berbayar atau mengklaim hasil.
 *
 * Tiga aturan yang dijaga modul ini:
 * 1. Fallback tidak boleh diam-diam kalau dependensinya WAJIB (`REQUIRE_*=1`).
 * 2. Jangan memanggil API berbayar tanpa tahu saldonya; saldo 0 berarti 402
 *    yang membuang satu putaran percobaan dan mengaburkan penyebabnya.
 * 3. Renderer prosedural tidak boleh diberi label fotoreal.
 *
 * Logikanya dipisah jadi fungsi murni (`evaluatePreflight`) supaya bisa diuji
 * tanpa menyentuh jaringan atau PATH mesin.
 */

export type CheckId = 'ffmpeg' | 'ffprobe' | 'piper' | 'model_tts' | 'llm' | 'video_berbayar' | 'fotoreal';

export interface CheckResult {
  id: CheckId;
  label: string;
  ok: boolean;
  wajib: boolean;
  catatan: string;
}

export interface Requirements {
  requirePiper: boolean;
  requireLlm: boolean;
  requirePaidVideo: boolean;
  photorealRequired: boolean;
}

export interface Probe {
  ffmpeg: boolean;
  ffprobe: boolean;
  piper: boolean;
  modelTts: string;
  /** Kunci LLM ada isinya (belum tentu bersaldo). */
  llmConfigured: boolean;
  /** Hasil cek saldo; `null` berarti belum/tidak diperiksa. */
  llmAvailable: boolean | null;
  llmBalanceUsd: string | null;
  llmNote: string;
  videoProviders: string[];
}

export interface Report {
  ok: boolean;
  checks: CheckResult[];
  wajibGagal: string[];
  requirements: Requirements;
  llm: { configured: boolean; available: boolean | null; balanceUsd: string | null; note: string };
  videoProviders: string[];
  checkedAt: string;
}

export const REASON = {
  noLlmKey: 'no_llm_key',
  balanceZero: 'deepseek_http_402_balance_zero',
  llmUnreachable: 'llm_unreachable',
  missingPaidVideo: 'missing_paid_video_key',
  noPhotoreal: 'photoreal_dependency_missing',
} as const;

/**
 * Kalimat manusia untuk kode alasan. Kode mesin tetap disimpan terpisah; yang
 * ini hanya untuk `catatan` yang dibaca pengguna di panel artefak.
 */
export function jelaskanAlasan(alasan: string): string {
  if (alasan.includes(REASON.balanceZero)) return 'saldo LLM habis (HTTP 402)';
  if (alasan.includes(REASON.noLlmKey)) return 'kunci LLM tidak diset';
  if (alasan.includes(REASON.llmUnreachable)) return `LLM tidak dapat dihubungi (${alasan.split(':')[1]?.trim() ?? 'jaringan'})`;
  if (alasan.startsWith('kunci ditolak')) return alasan;
  return alasan;
}

export function requirementsFromEnv(env: NodeJS.ProcessEnv = process.env): Requirements {
  const ya = (v?: string) => v === '1' || v === 'true';
  return {
    requirePiper: ya(env.REQUIRE_PIPER),
    requireLlm: ya(env.REQUIRE_LLM),
    requirePaidVideo: ya(env.REQUIRE_PAID_VIDEO),
    photorealRequired: ya(env.PHOTOREAL_REQUIRED),
  };
}

export function evaluatePreflight(req: Requirements, probe: Probe): Report {
  const checks: CheckResult[] = [];
  const tambah = (id: CheckId, label: string, ok: boolean, wajib: boolean, catatan: string) =>
    checks.push({ id, label, ok, wajib, catatan });

  tambah('ffmpeg', 'ffmpeg', probe.ffmpeg, true, probe.ffmpeg ? 'ada' : 'tidak ada di PATH');
  tambah('ffprobe', 'ffprobe', probe.ffprobe, true, probe.ffprobe ? 'ada' : 'tidak ada di PATH');
  tambah('piper', 'piper (TTS lokal)', probe.piper, req.requirePiper,
    probe.piper ? 'ada' : 'tidak ada: jalankan scripts/ensure-piper.sh');
  tambah('model_tts', 'model TTS Bahasa Indonesia', Boolean(probe.modelTts), req.requirePiper,
    probe.modelTts || 'tidak ada: scripts/ensure-piper.sh akan mengunduh');

  const llmOk = probe.llmConfigured && probe.llmAvailable === true;
  tambah('llm', 'LLM (saldo terpakai)', llmOk, req.requireLlm,
    !probe.llmConfigured ? `tidak diset (${REASON.noLlmKey})`
      : probe.llmAvailable === true ? `saldo ${probe.llmBalanceUsd ?? '?'} USD`
        : probe.llmNote || 'saldo tidak tersedia');

  const videoOk = probe.videoProviders.length > 0;
  tambah('video_berbayar', 'video/inference berbayar', videoOk, req.requirePaidVideo,
    videoOk ? probe.videoProviders.join(', ') : `tidak ada kunci (${REASON.missingPaidVideo})`);

  // Renderer prosedural selalu bisa jalan; yang tidak boleh adalah mengklaimnya
  // fotoreal atau mewajibkan fotoreal tanpa dependensi yang sanggup.
  tambah('fotoreal', 'dependensi fotoreal', videoOk, req.photorealRequired,
    videoOk ? 'ada penyedia' : `tidak ada Blender/NeRF/penyedia video (${REASON.noPhotoreal})`);

  const wajibGagal = checks.filter((c) => c.wajib && !c.ok).map((c) => c.id);
  return {
    ok: wajibGagal.length === 0,
    checks,
    wajibGagal,
    requirements: req,
    llm: { configured: probe.llmConfigured, available: probe.llmAvailable,
      balanceUsd: probe.llmBalanceUsd, note: probe.llmNote },
    videoProviders: probe.videoProviders,
    checkedAt: new Date().toISOString(),
  };
}

export const VIDEO_KEY_VARS = [
  'VIDEO_PROVIDER_API_KEY', 'RUNWAY_API_KEY', 'KLING_API_KEY', 'KLING_ACCESS_KEY',
  'REPLICATE_API_TOKEN', 'HF_TOKEN', 'ANIME_API_KEY',
] as const;

export function videoProvidersFromEnv(env: NodeJS.ProcessEnv = process.env): string[] {
  const ada = VIDEO_KEY_VARS.filter((k) => Boolean(env[k]?.trim()));
  if (env.VIDEO_PROVIDER_URL?.trim() && env.VIDEO_PROVIDER_API_KEY?.trim()) return ['video_provider', ...ada];
  return [...ada];
}

const BALANCE_FILE = path.join(paths.config, 'llm-balance.json');
const BALANCE_TTL_MS = 10 * 60_000;

interface BalanceCache {
  checkedAt: string;
  baseUrl: string;
  available: boolean | null;
  balanceUsd: string | null;
  note: string;
}

/**
 * Cek saldo DeepSeek (atau penyedia OpenAI-compatible yang punya endpoint
 * `/user/balance`). Hasil di-cache 10 menit: preflight boleh sering, tetapi
 * endpoint saldo tidak perlu dipanggil di setiap langkah agen.
 */
export async function checkLlmBalance(opts: { force?: boolean; fetchImpl?: typeof fetch } = {}): Promise<BalanceCache> {
  const baseUrl = (process.env.LLM_BASE_URL ?? '').replace(/\/$/, '');
  const apiKey = process.env.LLM_API_KEY ?? process.env.DEEPSEEK_API_KEY ?? '';
  const kosong: BalanceCache = { checkedAt: new Date().toISOString(), baseUrl, available: null,
    balanceUsd: null, note: 'tidak diperiksa' };
  if (!apiKey) return { ...kosong, available: false, note: REASON.noLlmKey };

  const cache = readJson<BalanceCache | null>(BALANCE_FILE, null);
  const segar = cache && cache.baseUrl === baseUrl &&
    Date.now() - Date.parse(cache.checkedAt) < BALANCE_TTL_MS;
  if (segar && !opts.force) return cache!;

  const doFetch = opts.fetchImpl ?? fetch;
  try {
    const res = await doFetch(`${baseUrl}/user/balance`, {
      headers: { authorization: `Bearer ${apiKey}` },
      signal: AbortSignal.timeout(6000),
    });
    if (!res.ok) {
      const note = res.status === 401 || res.status === 403 ? `kunci ditolak (HTTP ${res.status})`
        : res.status === 402 ? REASON.balanceZero
          : `HTTP ${res.status}`;
      const hasil = { ...kosong, available: false, note };
      writeJsonAtomic(BALANCE_FILE, hasil);
      return hasil;
    }
    const data = (await res.json()) as {
      is_available?: boolean;
      balance_infos?: { currency?: string; total_balance?: string }[];
    };
    const saldo = data.balance_infos?.[0]?.total_balance ?? null;
    const angka = saldo === null ? null : Number(saldo);
    const habis = angka !== null && Number.isFinite(angka) && angka <= 0;
    // Balasan tanpa `is_available` berarti endpoint ini bukan endpoint saldo
    // (banyak penyedia OpenAI-compatible tidak punya `/user/balance`). Itu
    // "tidak diketahui", bukan "saldo habis" — jangan gagalkan render karenanya.
    const dikenal = typeof data.is_available === 'boolean';
    const hasil: BalanceCache = {
      checkedAt: new Date().toISOString(),
      baseUrl,
      available: dikenal ? data.is_available === true && !habis : null,
      balanceUsd: saldo,
      note: !dikenal ? 'endpoint saldo tidak dikenal' : data.is_available !== true || habis ? REASON.balanceZero : 'siap',
    };
    writeJsonAtomic(BALANCE_FILE, hasil);
    return hasil;
  } catch (err) {
    const hasil = { ...kosong, available: null,
      note: `${REASON.llmUnreachable}: ${err instanceof Error ? err.message : String(err)}` };
    return hasil;
  }
}

/**
 * Boleh memanggil API berbayar atau tidak.
 *
 * Aturannya fail-closed hanya untuk yang SUDAH PASTI: saldo terbaca 0 atau
 * kunci ditolak. Kalau endpoint saldo tidak bisa dihubungi (`available ===
 * null`) pemanggilan tetap diizinkan, karena tidak semua penyedia
 * OpenAI-compatible menyediakan `/user/balance`; memblokir render hanya karena
 * pemeriksaan tidak tersedia akan membuat sistem rapuh tanpa manfaat.
 */
export async function llmReady(): Promise<{ ready: boolean; reason?: string; balanceUsd?: string | null }> {
  const b = await checkLlmBalance();
  if (b.available === false) return { ready: false, reason: b.note, balanceUsd: b.balanceUsd };
  return { ready: true, balanceUsd: b.balanceUsd };
}

/** Kandidat biner Piper selain PATH: sandbox/WSL sering memasangnya di venv. */
export function piperCandidates(env: NodeJS.ProcessEnv = process.env): string[] {
  return [
    env.PIPER_BIN ?? '',
    path.join(paths.root, 'tools', 'venv', 'bin', 'piper'),
    '/workspace/tools/venv/bin/piper',
    '/opt/piper/bin/piper',
  ].filter(Boolean);
}

export function resolvePiperBin(adaFile: (f: string) => boolean, adaDiPath: () => boolean): boolean {
  return piperCandidates().some(adaFile) || adaDiPath();
}

export function probeLocalTools(): Pick<Probe, 'ffmpeg' | 'ffprobe' | 'piper' | 'modelTts'> {
  const ada = (nam: string) => {
    const r = spawnSync(process.platform === 'win32' ? 'where' : 'which', [nam], { encoding: 'utf8' });
    return r.status === 0 && Boolean((r.stdout ?? '').trim());
  };
  const kandidat = [
    process.env.PIPER_MODEL ?? '',
    path.join(paths.assets, 'tts', 'id_ID-news_tts-medium.onnx'),
    '/workspace/tools/piper-voices/id_ID-news_tts-medium.onnx',
  ];
  // Piper di sandbox/WSL sering TIDAK ada di PATH: hanya lewat PIPER_BIN atau
  // venv terpisah. `which piper` saja memberi laporan palsu "tidak ada" untuk
  // mesin yang sebenarnya bisa menarasikan, dan dengan REQUIRE_PIPER=1 render
  // sehat akan diblokir.
  const piperBin = (f: string) => Boolean(f) && fs.existsSync(f);
  return {
    ffmpeg: ada('ffmpeg'),
    ffprobe: ada('ffprobe'),
    piper: resolvePiperBin(piperBin, () => ada('piper')),
    modelTts: kandidat.find((f) => f && fs.existsSync(f)) ?? '',
  };
}

export async function runPreflight(): Promise<Report> {
  const req = requirementsFromEnv();
  const lokal = probeLocalTools();
  const bal = await checkLlmBalance();
  const probe: Probe = {
    ...lokal,
    llmConfigured: Boolean(process.env.LLM_API_KEY || process.env.DEEPSEEK_API_KEY),
    llmAvailable: bal.available,
    llmBalanceUsd: bal.balanceUsd,
    llmNote: bal.note,
    videoProviders: videoProvidersFromEnv(),
  };
  return evaluatePreflight(req, probe);
}
