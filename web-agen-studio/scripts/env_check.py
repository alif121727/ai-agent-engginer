"""Tulis logs/env-check.txt: versi alat, ketersediaan mesin, RAM, disk."""
import importlib
import os
import platform
import shutil
import subprocess


def _jalankan(cmd: list) -> str:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip().splitlines()[0]
    except Exception as err:  # noqa: BLE001
        return f"gagal: {err}"


def main() -> None:
    baris = ["# Pemeriksaan lingkungan", ""]
    baris.append(f"python      {platform.python_version()} ({platform.system()} {platform.machine()})")
    for nama, cmd in (("node", ["node", "-v"]), ("npm", ["npm", "-v"]),
                      ("git", ["git", "--version"])):
        baris.append(f"{nama:11s} {_jalankan(cmd)}")
    ff = "/workspace/tools/bin/ffmpeg"
    baris.append(f"ffmpeg      {ff if os.path.exists(ff) else shutil.which('ffmpeg') or 'TIDAK ADA'}")
    piper = os.path.expanduser("~/.local/bin/piper")
    baris.append(f"piper       {piper if os.path.exists(piper) else shutil.which('piper') or 'TIDAK ADA'}")
    model = "assets/tts/id_ID-news_tts-medium.onnx"
    baris.append(f"model tts   {model if os.path.exists(model) else 'TIDAK ADA'}"
                 + (f" ({os.path.getsize(model)/1e6:.0f} MB)" if os.path.exists(model) else ""))
    baris.append("")
    baris.append("## Modul Python")
    for m in ("numpy", "PIL", "edge_tts", "gtts", "faster_whisper", "piper"):
        try:
            importlib.import_module(m)
            baris.append(f"{m:15s} ADA")
        except Exception:  # noqa: BLE001
            baris.append(f"{m:15s} TIDAK")
    baris.append("")
    total, _, bebas = shutil.disk_usage("/workspace")
    baris.append(f"disk /workspace  {total/1e9:.0f} GB total, {bebas/1e9:.0f} GB bebas")
    try:
        info = dict(l.split(":", 1) for l in open("/proc/meminfo"))
        baris.append(f"RAM              {int(info['MemTotal'].split()[0])/1e6:.1f} GB")
    except Exception:  # noqa: BLE001
        pass
    os.makedirs("logs", exist_ok=True)
    open("logs/env-check.txt", "w", encoding="utf-8").write("\n".join(baris) + "\n")
    print("\n".join(baris))


if __name__ == "__main__":
    main()
