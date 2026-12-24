#!/usr/bin/env python3
"""Builds the landing page into build/site.

usage: python3 tools/build_site.py

Needs `blood` and `wasm-ld` (from LLVM's lld, or name it in BLOOD_WASM_LD).
To look at it: python3 -m http.server -d build/site
"""
import html
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "site"


# What to colour in each language's samples: keywords, strings, and types and numbers.
KEYWORDS = {
    "blood": "namespace pub fn let for in if else match is needs fails assert return while loop test",
    "python": "for in if else def return import from while with as",
    "sh": "blood cd python python3 git pip",
}
TOKEN = re.compile(r'''(?P<s>b?"""[\s\S]*?"""|b?"(?:\\.|[^"\\])*")|(?P<w>[A-Za-z_]\w*)(?P<call>\()?|(?P<n>\d[\d.]*)|(?P<p>[^\w\s"]+)''')


def coloured(match):
    """A code sample with its words in spans."""
    language, code = match[1], html.unescape(match[2])
    words = KEYWORDS[language].split()

    def span(m):
        text = html.escape(m[0], quote=False)
        if m["w"]:
            word = m["w"]
            kind = "k" if word in words else "t" if word[0].isupper() and language != "sh" else "f" if m["call"] else ""
            word = f'<span class="{kind}">{word}</span>' if kind else word
            return word + ('<span class="p">(</span>' if m["call"] else "")
        kind = "s" if m["s"] else "t" if m["n"] else "p"
        return text if language == "sh" and kind != "s" else f'<span class="{kind}">{text}</span>'

    return f'<code class="{language}">{TOKEN.sub(span, code)}</code>'


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "site" / "www", OUT)
    page = OUT / "index.html"
    page.write_text(re.sub(r'<code class="(blood|python|sh)">(.*?)</code>', coloured, page.read_text(), flags=re.S))
    # What live.js runs in a worker.
    subprocess.run(["blood", "build", "--release", "live", "--cdylib", "--target", "wasm32-unknown-unknown",
                    "-o", OUT / "live.wasm"], cwd=ROOT, check=True)
    shutil.copy(ROOT / "pkg" / "bsoup" / "THIRD-PARTY-NOTICES.md", OUT / "notices.txt")
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file())
    print(f"ok: {OUT.relative_to(ROOT)}, {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
