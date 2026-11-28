/**
 * Asal-usul gambar yang dipakai render, ditulis dalam bentuk mesin supaya
 * pembaca (UI, QA, laporan) tidak menyebut stok arsip sebagai "render AI".
 *
 * `provider` pada aset berisi nama sumbernya: `local` (digambar prosedural),
 * `katalog`/`wikimedia`/`pexels`/`pixabay` (arsip dan stok bebas), atau id
 * adaptor berbayar (`runway`, `kling`, `seedance`, id image-gen).
 */

/** Sumber yang bebas biaya: bukan bukti bahwa penyedia berbayar dipakai. */
const SUMBER_BEBAS = new Set(['local', 'lokal', 'katalog', 'wikimedia', 'pexels', 'pixabay']);

export interface Provenance {
  /** Penyedia AI/berbayar yang benar-benar menghasilkan aset. */
  penyediaAi: string[];
  /** Arsip/stok bebas yang dipakai (foto atau klip), tetap bukan fotoreal. */
  arsipBebas: string[];
  video_provider: string;
  renderer: 'penyedia_ai+ffmpeg' | 'stok_arsip+ffmpeg' | 'ffmpeg_foto_diam';
  fallback_reason: 'missing_paid_video_key' | 'stock_footage_not_photoreal' | null;
  /**
   * Jalur ini tetap menyusun/menggabungkan media dengan ffmpeg; ia tidak
   * pernah layak disebut fotoreal, bahkan ketika ada klip dari penyedia AI.
   */
  photoreal: false;
}

export function provenanceFrom(providers: Array<string | undefined | null>): Provenance {
  const unik = [...new Set(providers.filter((p): p is string => Boolean(p && p.trim())))];
  const penyediaAi = unik.filter((p) => !SUMBER_BEBAS.has(p));
  const arsipBebas = unik.filter((p) => SUMBER_BEBAS.has(p) && p !== 'local' && p !== 'lokal');
  const renderer: Provenance['renderer'] = penyediaAi.length
    ? 'penyedia_ai+ffmpeg'
    : arsipBebas.length
      ? 'stok_arsip+ffmpeg'
      : 'ffmpeg_foto_diam';
  const fallback_reason: Provenance['fallback_reason'] =
    renderer === 'penyedia_ai+ffmpeg' ? null : renderer === 'stok_arsip+ffmpeg'
      ? 'stock_footage_not_photoreal'
      : 'missing_paid_video_key';
  return {
    penyediaAi,
    arsipBebas,
    video_provider: unik.length ? unik.join(',') : 'lokal',
    renderer,
    fallback_reason,
    photoreal: false,
  };
}
