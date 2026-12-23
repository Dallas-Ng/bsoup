#!/usr/bin/env python3
"""Builds the landing page into build/site.

usage: python3 tools/build_site.py

Needs `blood` and `wasm-ld` (from LLVM's lld, or name it in BLOOD_WASM_LD).
To look at it: python3 -m http.server -d build/site
"""
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "site"

# The host draws text in the system's fonts. The page has its own, and the demo measures code
# as 0.6 of its size, which not every system font is.
FONTS = {
    "ui-monospace,SFMono-Regular,Menlo,monospace": '"IBM Plex Mono",ui-monospace,Menlo,monospace',
    "system-ui,sans-serif": '"Schibsted Grotesk",system-ui,sans-serif',
}


def package(name):
    """The folder that Blood unpacked a locked package into."""
    lock = (ROOT / "package.lock").read_text()
    found = re.search(rf'name: "{re.escape(name)}"\n.*?hash: "blake3:(\w+)"', lock, re.S)
    return ROOT / ".blood" / "pkgs" / found[1]


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "site" / "www", OUT)
    # The demo that Blood's UI draws, and the scraper that live.js runs in a worker.
    for package_name, file in [("site", "surface.wasm"), ("live", "live.wasm")]:
        subprocess.run(["blood", "build", "--release", package_name, "--cdylib", "--target", "wasm32-unknown-unknown",
                        "-o", OUT / file], cwd=ROOT, check=True)
    for name in ["abi", "trap", "host", "window", "render", "editor"]:
        shutil.copyfile(package("ui.web") / "js" / f"{name}.js", OUT / f"{name}.js")
    shutil.copyfile(package("ui") / "linux" / "shaders.wgsl.inc", OUT / "ui.wgsl")
    render = OUT / "render.js"
    text = render.read_text()
    for old, new in FONTS.items():
        assert old in text, f"Blood's render.js no longer names {old}"
        text = text.replace(old, new)
    render.write_text(text)
    shutil.copy(ROOT / "THIRD-PARTY-NOTICES.md", OUT / "notices.txt")
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"ok: {OUT.relative_to(ROOT)}, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
