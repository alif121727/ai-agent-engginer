import '../core/env.ts';
import { Worker } from './worker.ts';
import { logger } from '../core/log.ts';
import { wireBus } from '../core/bus.ts';
import { runPreflight } from '../core/preflight.ts';

// Preflight sebelum menerima tugas: kalau dependensi WAJIB hilang
// (`REQUIRE_*=1`), worker menolak start dengan pesan jelas. Tanpa flag itu,
// kekurangan hanya dicatat — render tetap boleh jalan lewat jalur cadangan,
// tapi alasannya tertulis di log, bukan disembunyikan.
const pre = await runPreflight();
for (const c of pre.checks) {
  if (!c.ok) logger('worker').warn(`preflight: ${c.label} — ${c.catatan}`);
}
if (!pre.ok) {
  logger('worker').error(`preflight gagal: ${pre.wajibGagal.join(', ')} (tidak start)`);
  process.exit(2);
}

wireBus();
const worker = new Worker();
await worker.start();
logger('worker').info('worker siap menerima tugas');

const shutdown = async () => {
  logger('worker').info('menghentikan worker…');
  await worker.stop();
  process.exit(0);
};
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
