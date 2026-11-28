"""Jalankan seluruh uji berurutan. Berhenti di kegagalan pertama.

    python3 tests/run_all.py

Tahap: gerbang video -> tabrakan -> VFX -> API status -> suara -> build -> audit ->
deploy dry-run -> status fitur -> uji terima T01-T20.
"""
import subprocess
import sys

TAHAP = [
    ("uji video (gerbang dari file)", [sys.executable, "tests/check_video.py"]),
    ("uji tabrakan", [sys.executable, "tests/check_tabrakan.py"]),
    ("uji VFX (siklus hidup efek)", [sys.executable, "tests/check_vfx.py"]),
    ("uji agen", [sys.executable, "tests/check_agent.py"]),
    ("uji narasi (kalau ada)", [sys.executable, "tests/check_narasi.py"]),
    ("uji API status", [sys.executable, "tests/test_api_status.py"]),
    ("uji suara T11/T12", [sys.executable, "tests/voice_acceptance.py"]),
    ("build dist", [sys.executable, "pipeline/build/build_site.py"]),
    ("audit halaman", [sys.executable, "pipeline/qa/audit_site.py", "--dir", "dist"]),
    ("deploy dry-run", [sys.executable, "pipeline/deploy/dry_run.py"]),
    ("status 210 fitur", [sys.executable, "tests/features_report.py"]),
    ("uji terima T01-T20", [sys.executable, "tests/acceptance.py"]),
]


def main() -> None:
    gagal = 0
    for nama, perintah in TAHAP:
        print(f"\n=== {nama} ===", flush=True)
        if subprocess.run(perintah).returncode != 0:
            gagal += 1
            print(f"!!! GAGAL: {nama}", flush=True)
    print(f"\nSelesai: {len(TAHAP)-gagal}/{len(TAHAP)} tahap lulus")
    sys.exit(1 if gagal else 0)


if __name__ == "__main__":
    main()
