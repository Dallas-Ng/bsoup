#!/usr/bin/env python3
# /// script
# requires-python = "==3.12.*"
# dependencies = ["beautifulsoup4==4.15.0", "soupsieve==4.1.6", "playwright"]
# ///
"""Draws the film at the top of the README, from tools/promo/promo.html and the figures in tools/bench/results.json.

usage: uv run tools/promo.py [--mp4 FILE.mp4] [--stills FOLDER SECOND ...] [--browser CHROMIUM]

It writes docs/images/promo.gif. --mp4 also writes a sharper film, to post elsewhere. --stills writes only single
frames, to look at. Needs `ffmpeg` and a Chromium: name yours with --browser, or run
`uv run --with playwright playwright install chromium`.
"""
import argparse
import base64
import json
import subprocess
import tempfile
from pathlib import Path

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from bench import ms, summary

ROOT = Path(__file__).resolve().parent.parent
FPS = 50  # The GIF has every second one, since a GIF counts in hundredths of a second.


def figures():
    real, = (r for r in json.loads((ROOT / "tools/bench/results.json").read_text())["results"] if r["page"] != "generated.html")
    ours, theirs = (summary(real)[0][e]["parse"] for e in ("bsoup", "html.parser"))
    say = lambda ns: f"{ms(ns).removesuffix('.0')} ms"
    return {"ours": say(ours), "theirs": say(theirs), "ours_ms": ours / 1e6, "theirs_ms": theirs / 1e6, "ratio": f"{theirs / ours:.0f}"}


def check(page):
    """The film shows a broken page, its tree and a search. Beautiful Soup has to agree with all three."""
    soup = BeautifulSoup(page.evaluate("source"), "html.parser")
    assert str(soup) == page.evaluate("tidy"), f"Beautiful Soup makes {soup}"
    words = page.evaluate("pieces.filter(p => /^[A-Z]/.test(p.text)).map(p => p.text)")
    assert [a.get_text() for a in soup.select("li > a")] == words


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--mp4", type=Path)
    args.add_argument("--stills", nargs="+", metavar=("FOLDER", "SECOND"))
    args.add_argument("--browser")
    args = args.parse_args()
    with sync_playwright() as play, tempfile.TemporaryDirectory() as tmp:
        browser = play.chromium.launch(executable_path=args.browser, args=["--allow-file-access-from-files"])
        page = browser.new_page()
        page.goto((ROOT / "tools/promo/promo.html").as_uri())
        page.evaluate("async given => { await ready; figures = given; size(1920) }", figures())
        check(page)
        shot = lambda t: base64.b64decode(page.evaluate("t => { frame(t); return canvas.toDataURL('image/png').split(',')[1] }", t))
        if args.stills:
            folder = Path(args.stills[0])
            folder.mkdir(parents=True, exist_ok=True)
            for t in args.stills[1:]:
                (folder / f"{float(t):05.2f}.png").write_bytes(shot(float(t)))
            return
        film = Path(tmp) / "film.mkv"  # Every frame, with nothing lost.
        ffmpeg = ["ffmpeg", "-v", "error", "-y"]
        with subprocess.Popen([*ffmpeg, "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-", "-c:v", "libx264rgb",
                               "-qp", "0", "-preset", "ultrafast", film], stdin=subprocess.PIPE) as pipe:
            for n in range(page.evaluate("LENGTH") * FPS):
                pipe.stdin.write(shot(n / FPS))
            pipe.stdin.close()
        assert pipe.returncode == 0
        small = "fps=25,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=32:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle"
        gif = ROOT / "docs/images/promo.gif"
        subprocess.run([*ffmpeg, "-i", film, "-vf", small, gif], check=True)
        print(f"{gif.relative_to(ROOT)}: {gif.stat().st_size / 1e6:.1f} MB")
        if args.mp4:
            subprocess.run([*ffmpeg, "-i", film, "-vf", "scale=out_color_matrix=bt709", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.mp4], check=True)


if __name__ == "__main__":
    main()
