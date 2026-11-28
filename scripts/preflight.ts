/**
 * Preflight baris perintah: `bash scripts/preflight.sh` atau
 * `node --experimental-strip-types scripts/preflight.ts`.
 *
 * Menulis `logs/preflight.json` supaya keputusan fallback bisa ditelusuri
 * belakangan, dan keluar dengan kode 1 hanya bila dependensi yang WAJIB
 * (`REQUIRE_*=1`, `PHOTOREAL_REQUIRED=1`) tidak tersedia. Tanpa flag itu,
 * preflight melaporkan peringatan dan render tetap boleh jalan dengan jalur
 * cadangan — tapi alasannya tercatat, bukan disembunyikan.
 */
import fs from 'node:fs';
import path from 'node:path';
import { runPreflight } from '../src/core/preflight.ts';
import { paths } from '../src/core/fsx.ts';

const laporan = await runPreflight();

const ikon = (ok: boolean, wajib: boolean) => (ok ? 'OK  ' : wajib ? 'GAGAL' : 'WARN ');
for (const c of laporan.checks) {
  console.log(`${ikon(c.ok, c.wajib)} ${c.label}${c.wajib && !c.ok ? ' (wajib)' : ''} — ${c.catatan}`);
}

const target = path.join(paths.root, 'logs', 'preflight.json');
fs.mkdirSync(path.dirname(target), { recursive: true });
fs.writeFileSync(target, `${JSON.stringify(laporan, null, 2)}\n`);
console.log(`\nlaporan: ${target}`);

if (!laporan.ok) {
  console.error(`preflight gagal: ${laporan.wajibGagal.join(', ')}`);
  process.exit(1);
}
console.log('preflight lulus.');
