#!/usr/bin/env python3
"""Builds the landing page into build/site.

usage: python3 tools/build_site.py

Needs `blood` and `wasm-ld` (from LLVM's lld, or name it in BLOOD_WASM_LD).
To look at it: python3 -m http.server -d build/site
"""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "site"


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "site" / "www", OUT)
    # What live.js runs in a worker.
    subprocess.run(["blood", "build", "--release", "live", "--cdylib", "--target", "wasm32-unknown-unknown",
                    "-o", OUT / "live.wasm"], cwd=ROOT, check=True)
    shutil.copy(ROOT / "THIRD-PARTY-NOTICES.md", OUT / "notices.txt")
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"ok: {OUT.relative_to(ROOT)}, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
