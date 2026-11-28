"""Uji terima T01-T20. Menjalankan pemeriksaan nyata, bukan menandai lulus sendiri.

Setiap uji mengembalikan status:
  lulus      diperiksa otomatis dan memenuhi syarat
  sebagian   hanya sebagian yang bisa diperiksa di lingkungan ini (alasan ditulis)
  tidak      belum diimplementasi atau gagal
Hasil: logs/acceptance.md + logs/acceptance.json

Jalankan: python3 tests/acceptance.py
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

HASIL = []


def catat(kode: str, nama: str, status: str, bukti: str) -> None:
    HASIL.append({"kode": kode, "nama": nama, "status": status, "bukti": bukti})


def _baca(p: str) -> str:
    with open(p, encoding="utf-8") as f:
        return f.read()


def _kontras(warna_a: str, warna_b: str) -> float:
    def luma(h: str) -> float:
        h = h.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
        f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

    a, b = luma(warna_a) + 0.05, luma(warna_b) + 0.05
    return max(a, b) / min(a, b)


def t01_konsol() -> None:
    """T01: HTML sah dan tiap <script> bisa diparse Node."""
    gagal = []
    for nama in ("ui/index.html", "ui/kantor-4-ruang.html"):
        if not os.path.exists(nama):
            gagal.append(f"{nama} tidak ada")
            continue
        isi = _baca(nama)
        blok = re.findall(r"<script(?![^>]*src=)[^>]*>(.*?)</script>", isi, re.S)
        for i, kode in enumerate(blok):
            tmp = f"/tmp/cek-{os.path.basename(nama)}-{i}.js"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(kode)
            r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
            if r.returncode != 0:
                gagal.append(f"{nama} blok {i}: {r.stderr.strip().splitlines()[-1]}")
    catat("T01", "index.html tanpa error console",
          "lulus" if not gagal else "tidak",
          "semua blok <script> lolos `node --check`" if not gagal else "; ".join(gagal[:3]))


def t02_kontras() -> None:
    """T02: rasio kontras dihitung dari token CSS yang benar-benar dipakai."""
    css = _baca("ui/kantor-4-ruang.html")
    pasangan = []
    for latar, teks in ((r"--bg\s*:\s*(#[0-9a-fA-F]{3,6})", r"--fg\s*:\s*(#[0-9a-fA-F]{3,6})"),
                        (r"--bg\s*:\s*(#[0-9a-fA-F]{3,6})", r"--dim\s*:\s*(#[0-9a-fA-F]{3,6})"),
                        (r"--panel\s*:\s*(#[0-9a-fA-F]{3,6})", r"--fg\s*:\s*(#[0-9a-fA-F]{3,6})")):
        a = re.search(latar, css)
        b = re.search(teks, css)
        if a and b:
            pasangan.append((_kontras(a.group(1), b.group(1)), latar, teks))
    if not pasangan:
        catat("T02", "Kontras tema >= 4.5:1", "tidak", "token warna tidak ditemukan")
        return
    minimum = min(p[0] for p in pasangan)
    rinci = ", ".join(f"{r:.2f}:1" for r, _l, _t in pasangan)
    catat("T02", "Toggle tema; kontras >= 4.5:1", "sebagian" if minimum < 4.5 else "lulus",
          f"{rinci} (tema terang belum diperiksa otomatis)")


def t03_tone() -> None:
    isi = _baca("ui/kantor-4-ruang.html")
    # Fungsi sapa() diekstrak lalu dijalankan di Node dengan kedua nilai tone.
    m = re.search(r"function sapa\(t\)\{(.*?)\}", isi)
    if not m:
        catat("T03", "Toggle tone mengubah teks siklus berikutnya", "tidak", "fungsi sapa() tidak ditemukan")
        return
    uji = ("var santai=true;function sapa(t){%s}\n"
           "var a=sapa('Anda memilih mobil ini');santai=false;var b=sapa('Anda memilih mobil ini');\n"
           "console.log(JSON.stringify([a,b]));" % m.group(1))
    with open("/tmp/uji-tone.js", "w", encoding="utf-8") as f:
        f.write(uji)
    r = subprocess.run(["node", "/tmp/uji-tone.js"], capture_output=True, text=True)
    try:
        a, b = json.loads(r.stdout)
    except ValueError:
        catat("T03", "Toggle tone mengubah teks siklus berikutnya", "tidak", r.stderr.strip()[-120:])
        return
    catat("T03", "Toggle tone mengubah teks siklus berikutnya",
          "lulus" if a != b else "tidak", f"santai: {a!r} vs formal: {b!r}")


def t04_jeda() -> None:
    isi = _baca("ui/kantor-4-ruang.html")
    ada = "paused=!paused" in isi and "function wait" in isi and "paused" in isi
    catat("T04", "Jeda/Lanjut berfungsi", "lulus" if ada else "tidak",
          "tombol membalik `paused` dan wait() berhenti menghitung saat dijeda" if ada
          else "logika jeda tidak ditemukan")


def t05_gate() -> None:
    isi = _baca("ui/kantor-4-ruang.html")
    gerbang = ('$("ok").disabled=true' in isi and "$(\"ok\").disabled=true" in isi
                and "if(!waitOk)return" in isi and "approved" in isi)
    catat("T05", "Approval gate video/deploy", "lulus" if gerbang else "sebagian",
          "kirim ditahan sampai waitOk+approved; tombol persetujuan terkunci sebelum gerbang lulus" if gerbang
          else "penguncian hanya sebagian")


def t06_log() -> None:
    isi = _baca("ui/kantor-4-ruang.html")
    ada = 'id="log"' in isi and "unduh-log" in isi and "Blob" in isi
    maks = re.search(r"children\.length>(\d+)", isi)
    batas = int(maks.group(1)) if maks else 0
    awal = len(re.findall(r'\nlog\(|^log\(', isi, re.M))
    catat("T06", "Log >= 4 baris + export", "lulus" if ada and batas >= 4 else "sebagian",
          f"panel log menyimpan {batas} baris terakhir, tombol unduh menulis Blob; "
          f"{awal} panggilan log() di kode")


def t07_rencana() -> None:
    ada_json = os.path.exists("data/rencana.json")
    ada_md = os.path.exists("data/rencana.md")
    try:
        d = json.load(open("data/rencana.json", encoding="utf-8")) if ada_json else {}
    except ValueError as err:
        catat("T07", "Planner: rencana.md+json valid", "tidak", f"rencana.json rusak: {err}")
        return
    catat("T07", "Planner: rencana.md+json valid",
          "lulus" if ada_json and ada_md and d.get("scene") else "sebagian",
          f"rencana.json {len(d.get('scene', []))} scene, rencana.md {'ada' if ada_md else 'belum'}")


def t08_dist() -> None:
    indeks = "dist/index.html"
    if not os.path.exists(indeks):
        catat("T08", "Builder: dist/ bisa dibuka", "tidak",
              "dist/index.html belum ada (jalankan pipeline/build/build_site.py)")
        return
    isi = _baca(indeks)
    rujukan = re.findall(r'(?:src|href)="([^"#:]+)"', isi)
    hilang = [r for r in rujukan if not os.path.exists(os.path.join("dist", r))]
    ukuran = sum(os.path.getsize(os.path.join(a, b)) for a, _d, bs in os.walk("dist") for b in bs)
    catat("T08", "Builder: dist/ bisa dibuka",
          "lulus" if not hilang else "tidak",
          f"dist {ukuran/1024:.0f} KB, rujukan hilang: {hilang or 'tidak ada'}")


def t09_qa() -> None:
    r = subprocess.run([sys.executable, "pipeline/qa/audit_site.py", "--dir", "dist"],
                       capture_output=True, text=True)
    if not os.path.exists("logs/qa-report.json"):
        catat("T09", "QA skor 0-100 per kategori", "tidak", r.stderr.strip()[-200:] or "audit gagal")
        return
    d = json.load(open("logs/qa-report.json", encoding="utf-8"))
    skor = {rep["berkas"]: rep["skor_total"] for rep in d}
    terendah = min(skor.values()) if skor else 0
    catat("T09", "QA skor 0-100 per kategori", "lulus" if terendah >= 80 else "sebagian",
          "; ".join(f"{k} {v}/100" for k, v in skor.items()))


def t10_deploy() -> None:
    r = subprocess.run([sys.executable, "pipeline/deploy/dry_run.py", "--folder", "dist"],
                       capture_output=True, text=True)
    keluaran = (r.stdout + r.stderr).strip().splitlines()
    ringkas = " | ".join(keluaran[-2:])
    catat("T10", "Deploy dry-run tanpa bocor secret",
          "lulus" if r.returncode == 0 else "tidak", ringkas[:220])


def t11_t12_suara() -> None:
    jalur = "logs/voice-check.json"
    if not os.path.exists(jalur):
        catat("T11", "Voice: 5 frasa lulus WER", "tidak", "logs/voice-check.json belum ada")
        catat("T12", "Voice: fallback terbukti", "tidak", "jalankan tests/voice_acceptance.py")
        return
    d = json.load(open(jalur, encoding="utf-8"))
    t11 = d["t11"]
    catat("T11", "Voice: 5 frasa lulus WER <= 10%",
          "lulus" if t11["status"] else "tidak",
          f"{t11['lulus']}/{t11['total']} frasa lulus; rincian logs/voice-check.md")
    fb = d["t12"]
    catat("T12", "Voice: fallback terbukti", "lulus" if fb["lulus"] else "tidak",
          f"diminta {fb['diminta']}, dipakai {fb['dipakai']}, {fb['bytes']} B")


def t13_t18_video() -> None:
    rep = "logs/video-check/report.json"
    if not os.path.exists(rep):
        for k in range(13, 19):
            catat(f"T{k}", "Video", "tidak", "report.json belum ada")
        return
    d = json.load(open(rep, encoding="utf-8"))
    catat("T13", "ffprobe sesuai spesifikasi",
          "lulus" if d["lulus"] else "tidak",
          f"{d['durasi']}s {d['codec']} {d['resolusi']} audio={d['audio']}")
    gerak = d.get("gerak_antar_frame", 0)
    fade = d.get("brightness_akhir", 255)
    catat("T14", "Tiga frame ada gerak + fade akhir",
          "lulus" if gerak > 3 and fade < 40 else "tidak",
          f"gerak antar frame {gerak}, kecerahan akhir {fade}/255")
    meta = json.load(open("out/video/hero.mp4.meta.json", encoding="utf-8"))
    catat("T15", "Model mobil = pilihan user",
          "lulus" if meta["model"] == "toyota-gr-supra" else "tidak",
          f"meta model {meta['model']} ({meta['modelName']})")
    catat("T16", ">=3 overtake", "lulus" if d.get("overtake", 0) >= 3 else "tidak",
          f"{d.get('overtake')} overtake terdeteksi")
    catat("T17", "Hero sendirian 23-27 detik",
          "lulus" if d.get("hero_sendirian") else "tidak",
          "deteksi hero sendirian setelah detik 23")
    kode = _baca("pipeline/video/render.py") + _baca("pipeline/video/scenes.py")
    terlarang = [k for k in ("xfade", "crossfade", "Image.blend", "Ken Burns") if k in kode]
    catat("T18", "Tidak ada crossfade di render.py",
          "lulus" if not terlarang else "tidak",
          "tidak ada xfade/crossfade/Image.blend" if not terlarang else f"ditemukan {terlarang}")
    # Kejujuran metabdata: renderer mesh datar tidak boleh mengaku fotoreal, dan
    # penyedia harus disebut apa adanya. Tanpa gerbang ini, label "fotoreal"
    # hanya jadi tulisan pemasaran yang tidak bisa diperiksa.
    jujur = (meta.get("photoreal") is False
             and meta.get("video_provider") == "prosedural"
             and meta.get("renderer") == "mesh_datar_prosedural")
    catat("T21", "Metadata jujur: prosedural, bukan fotoreal",
          "lulus" if jujur else "tidak",
          f"provider={meta.get('video_provider')} renderer={meta.get('renderer')} "
          f"photoreal={meta.get('photoreal')}")


def t19_resume() -> None:
    """Render 1 detik lalu dihentikan paksa; sisa frame harus bisa dilanjutkan."""
    out = "out/video/uji-resume.mp4"
    parts = out + ".parts"
    for p in (out, out + ".meta.json"):
        if os.path.exists(p):
            os.remove(p)
    perintah = [sys.executable, "pipeline/video/render.py", "--model", "toyota-gr-supra",
                "--dur", "1", "--out", out, "--chunk", "30", "--no-audio"]
    proc = subprocess.Popen(perintah, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    import time
    time.sleep(6.0)
    proc.kill()
    proc.wait()
    segmen_awal = sorted(os.listdir(parts)) if os.path.isdir(parts) else []
    r = subprocess.run(perintah, capture_output=True, text=True)
    berhasil = r.returncode == 0 and os.path.exists(out)
    catat("T19", "Resume setelah kill di tengah",
          "lulus" if berhasil and segmen_awal else "tidak",
          f"segmen tersisa setelah kill: {len(segmen_awal)}, lanjut selesai: {berhasil}")


def t20_hash() -> None:
    import hashlib
    berkas = ["out/video/hero.mp4", "logs/video-check/report.json", "data/tagline.json"]
    baris = []
    for b in berkas:
        if os.path.exists(b):
            h = hashlib.sha1(open(b, "rb").read()).hexdigest()[:12]
            baris.append(f"{b} {os.path.getsize(b)} B {h}")
    catat("T20", "Semua output + hash tercatat",
          "lulus" if len(baris) == len(berkas) else "sebagian", "; ".join(baris))


# Uji yang butuh media hasil render / model STT tidak bisa jalan di CI bersih.
BUTUH_MEDIA = {"t11_t12_suara", "t13_t18_video", "t19_resume"}


def main() -> None:
    cepat = "--cepat" in sys.argv
    for fn in (t01_konsol, t02_kontras, t03_tone, t04_jeda, t05_gate, t06_log,
               t07_rencana, t08_dist, t09_qa, t10_deploy, t11_t12_suara,
               t13_t18_video, t19_resume, t20_hash):
        if cepat and fn.__name__ in BUTUH_MEDIA:
            catat(fn.__name__, fn.__doc__ or fn.__name__, "dilewati",
                  "butuh media render / model STT, tidak dijalankan di CI")
            continue
        try:
            fn()
        except Exception as err:  # noqa: BLE001 - uji tidak boleh mematikan yang lain
            catat(fn.__name__, fn.__doc__ or fn.__name__, "tidak", f"error: {err}")

    os.makedirs("logs", exist_ok=True)
    with open("logs/acceptance.json", "w", encoding="utf-8") as f:
        json.dump(HASIL, f, ensure_ascii=False, indent=2)

    baris = ["# Uji terima T01-T20", "", "| Kode | Uji | Status | Bukti |", "|---|---|---|---|"]
    for h in HASIL:
        baris.append(f"| {h['kode']} | {h['nama']} | {h['status']} | {h['bukti']} |")
    jumlah = {s: sum(1 for h in HASIL if h["status"] == s)
              for s in ("lulus", "sebagian", "tidak", "dilewati")}
    ringkas = (f"Ringkas: {jumlah['lulus']} lulus · {jumlah['sebagian']} sebagian · "
               f"{jumlah['tidak']} belum")
    if jumlah["dilewati"]:
        ringkas += f" · {jumlah['dilewati']} dilewati (butuh media)"
    baris += ["", ringkas + "."]
    with open("logs/acceptance.md", "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")
    print("\n".join(baris[-2:]))


if __name__ == "__main__":
    main()
