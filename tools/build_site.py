#!/usr/bin/env python3
"""Builds the site, the landing page and the documentation, into build/site.

usage: python3 tools/build_site.py

Needs what tools/requirements.txt names, `blood` and `wasm-ld` (from LLVM's lld, or name it in BLOOD_WASM_LD).
To look at it: python3 -m http.server -d build/site
"""
import re
import shutil
import subprocess
from pathlib import Path

import build_docs
from highlight import coloured

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "site"


def landing(out):
    """The landing page's files in `out`, without the part that needs Blood."""
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT / "site" / "www", out)
    page = out / "index.html"
    page.write_text(re.sub(r'<code class="(blood|python|sh)">(.*?)</code>', coloured, page.read_text(), flags=re.S))
    shutil.copy(ROOT / "THIRD-PARTY-NOTICES.md", out / "notices.txt")


def main():
    landing(OUT)
    # Before the slow part, since it stops at a broken link.
    build_docs.build(OUT)
    # What live.js runs in a worker.
    subprocess.run(["blood", "build", "--release", "live", "--cdylib", "--target", "wasm32-unknown-unknown",
                    "-o", OUT / "live.wasm"], cwd=ROOT, check=True)
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"ok: {OUT.relative_to(ROOT)}, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
